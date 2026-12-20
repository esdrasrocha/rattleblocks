"""Compare package behavior on synthetic records in pandas and Spark."""
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sys
import tempfile
import time

import pandas as pd
import pyarrow
from pyspark.sql import SparkSession, functions as F
from pycpfcnpj import cpf, cnpj
from stdnum.br import cpf as std_cpf, cnpj as std_cnpj
from validate_docbr import CPF, CNPJ

from brdocs import validate_many
from brdocs.spark import add_validation
from compare import samples

CHECKS = {
    "validate-docbr": (CPF().validate, CNPJ().validate),
    "pycpfcnpj": (cpf.validate, cnpj.validate),
    "python-stdnum": (std_cpf.is_valid, std_cnpj.is_valid),
}


def corpus():
    rows = []
    for k in ("cpf", "cnpj"):
        values, outcomes = samples(k, 50_000, 20261220)
        for x, y in zip(values, outcomes):
            rows.append((k, x, y))
    return rows


def safe(check):
    def decide(x):
        try:
            return bool(check(x))
        except (ValueError, TypeError, IndexError):
            return None
    return decide


def main(spark):
    data = corpus()
    pdf = pd.DataFrame(data, columns=["kind", "doc", "expected"])
    base = spark.createDataFrame(data, "kind string, doc string, expected boolean").cache()
    assert base.count() == len(data)
    results = {}
    for name in (*CHECKS, "brdocs"):
        print(name, file=sys.stderr, flush=True)
        pieces = []
        for idx, k in enumerate(("cpf", "cnpj")):
            frame = base.where(F.col("kind") == k)
            column = pdf.loc[pdf.kind == k, "doc"]
            if name == "brdocs":
                spark_df = add_validation(frame, "doc", k)
                compute = lambda x, kind=k: validate_many(kind, x)
            else:
                check = safe(CHECKS[name][idx])
                fn = F.udf(check, "boolean", useArrow=False)
                spark_df = frame.withColumn("doc_valid", fn("doc"))
                compute = lambda x, f=check: x.map(f).tolist()
            pieces.append((column, compute, spark_df.select("expected", "doc_valid")))
        output = pieces[0][2].unionByName(pieces[1][2])
        mismatch = ~F.col("doc_valid").eqNullSafe(F.col("expected"))
        query = output.agg(F.count("*"), F.sum(mismatch.cast("int")),
                           F.sum(F.col("doc_valid").isNull().cast("int")))
        query.first()
        start = time.perf_counter()
        n, disagreements, errors = query.first()
        seconds = time.perf_counter() - start
        start = time.perf_counter()
        actual = [y for column, compute, _ in pieces for y in compute(column)]
        pandas_s = time.perf_counter() - start
        assert n == len(actual) == len(data)
        assert sum(a != r[2] for a, r in zip(actual, data)) == disagreements
        assert sum(a is None for a in actual) == errors
        results[name] = dict(pandas_seconds=pandas_s, spark_seconds=seconds,
                             disagreements=disagreements, exceptions=errors)
    print(json.dumps(dict(rows=len(data), python=platform.python_version(), pandas=pd.__version__,
                          spark=spark.version, master=spark.sparkContext.master, pyarrow=pyarrow.__version__,
                          versions={lib: version(lib) for lib in (*CHECKS, "rattle-br-docs")}, results=results),
                     indent=2))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        session = (SparkSession.builder.master("local[4]").appName("brdocs-libraries")
                   .config("spark.ui.enabled", "false").config("spark.ui.showConsoleProgress", "false")
                   .config("spark.sql.warehouse.dir", work).getOrCreate())
        try:
            main(session)
        finally:
            session.stop()
