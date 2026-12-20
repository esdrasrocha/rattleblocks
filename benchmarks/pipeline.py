"""Local Spark benchmark. All plans must consume and check every decision."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import sys
import tempfile
import time

import pandas as pd
import pyarrow
from pyspark.sql import SparkSession, functions as F

from brdocs.spark import add_validation
from compare import samples
from reference import WEIGHTS, python_check

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from check import cases

BINARY = ROOT / "out/brcheck"
KINDS = ("cpf", "cnpj")
METHODS = ("spark_sql", "python_udf", "pandas_udf", "rattle")
POOL = 5000


def sql_check(df, kind):
    """Spark column expressions only. Keep mask checks separate from arithmetic."""
    raw = F.col("doc")
    # Bind the two transformations to their own projections. Inlining them
    # into every substring would normalize the same text many times.
    df = df.withColumn("clean", F.trim(raw, F.lit(" \t\f")))
    clean = F.col("clean")
    pattern = (r"[0-9]{11}|[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}" if kind == "cpf"
               else r"[a-zA-Z0-9]{12}[0-9]{2}|[a-zA-Z0-9]{2}\.[a-zA-Z0-9]{3}\.[a-zA-Z0-9]{3}/[a-zA-Z0-9]{4}-[0-9]{2}")
    shape = clean.rlike(r"\A(?:" + pattern + r")\z")
    df = df.withColumn("compact", F.translate(clean, "abcdefghijklmnopqrstuvwxyz.-/", "ABCDEFGHIJKLMNOPQRSTUVWXYZ"))
    doc = F.col("compact")
    varied = ~doc.rlike(r"\A(.)\1+\z")
    first, second = WEIGHTS[kind]
    values = [F.ascii(F.substring(doc, i + 1, 1)) - 48 for i in range(len(first) + 2)]

    def digit(weights, extra):
        total = sum(x * w for x, w in zip(values, weights)) + extra
        return (10 * total % 11) % 10

    ok = (values[-2] == digit(first, 0)) & (values[-1] == digit(second, 2 * values[-2]))
    return df.withColumn("doc_valid", F.when(raw.isNull(), F.lit(None).cast("boolean"))
                         .otherwise(shape & varied & ok))


def run_method(df, kind, method, digest):
    if method == "rattle":
        return add_validation(df, "doc", kind, binary=BINARY, sha256=digest)
    if method == "spark_sql":
        return sql_check(df, kind)
    elif method == "python_udf":
        check = F.udf(lambda x: python_check(kind, x), "boolean", useArrow=False)
        decision = check("doc")
    elif method == "pandas_udf":
        @F.pandas_udf("boolean")
        def check(xs: pd.Series) -> pd.Series:
            return pd.Series([python_check(kind, x) for x in xs], dtype="boolean", index=xs.index)
        decision = check("doc")
    else:
        raise ValueError(method)
    return df.withColumn("doc_valid", decision)


def audit(df):
    # A simple count() lets Catalyst prune the validator. Use its actual result.
    bad = ~F.col("doc_valid").eqNullSafe(F.col("expected"))
    return df.agg(F.count("*").alias("n"), F.sum(bad.cast("long")).alias("errors"))


def pool(kind, seed):
    docs, expected = samples(kind, POOL, seed)
    for i in range(0, POOL, 10):
        docs[i], expected[i] = None, None
        docs[i+1], expected[i+1] = ("00000000000" if kind == "cpf" else "12.ABC.345/01DE-Z5"), False
    return list(zip(docs, expected))


def run(spark, args):
    spark.sparkContext.addPyFile(str(ROOT / "benchmarks/reference.py"))
    digest = hashlib.sha256(BINARY.read_bytes()).hexdigest()
    cpu = next((s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                if s.startswith("model name")), platform.machine())
    info = dict(spark=spark.version, python=platform.python_version(), pandas=pd.__version__,
                pyarrow=pyarrow.__version__, java=spark.sparkContext._jvm.java.lang.System.getProperty("java.version"),
                cpu=cpu, affinity=len(os.sched_getaffinity(0)), master=spark.sparkContext.master,
                partitions_per_kind=args.partitions, arrow_batch=10000, seed=args.seed,
                pool_per_kind=POOL, binary_sha256=digest, results=[])
    dims = {}
    for kind in KINDS:
        rows = pool(kind, args.seed)
        dims[kind] = spark.createDataFrame([(i, d, v) for i, (d, v) in enumerate(rows)],
                                          "k long, doc string, expected boolean").cache()
        assert dims[kind].count() == POOL
        checks = list(cases(kind)) + [(None, None), ("123\n456", False), ("\r", False)]
        tiny = spark.createDataFrame(checks, "doc string, expected boolean").cache()
        for method in METHODS:
            row = audit(run_method(tiny, kind, method, digest)).first()
            if row.n != len(checks) or row.errors:
                raise AssertionError(f"{kind} {method} failed {row.errors} fixtures")
        tiny.unpersist()
        print(kind, "preflight passed", file=sys.stderr, flush=True)

    def query(size, method):
        parts = []
        for kind in KINDS:
            ids = spark.range(size // 2, numPartitions=args.partitions)
            source = ids.select((F.col("id") % POOL).alias("k")).join(F.broadcast(dims[kind]), "k")
            result = run_method(source, kind, method, digest)
            parts.append(result.select("doc_valid", "expected"))
        return audit(parts[0].unionByName(parts[1]))

    def measure(size, method, warm=False):
        q = query(size, method)
        start = time.perf_counter_ns()
        row = q.first()
        seconds = (time.perf_counter_ns() - start) / 1e9
        if row.n != size or row.errors != 0:
            raise RuntimeError(f"Incorrect row count or decisions for {method}: {row}")
        print("warm" if warm else "run", size, method, seconds, file=sys.stderr, flush=True)
        return seconds

    for method in METHODS:
        measure(100_000, method, warm=True)
    rng = random.Random(args.seed)
    for size in args.sizes:
        for i in range(args.repeats):
            order = list(METHODS)
            rng.shuffle(order)
            for method in order:
                seconds = measure(size, method)
                info["results"].append(dict(rows=size, method=method, trial=i+1, seconds=seconds, mismatches=0))
                args.output.write_text(json.dumps(info, indent=2) + "\n")
    for d in dims.values():
        d.unpersist()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sizes", nargs="+", type=int, default=[1_000_000, 10_000_000, 100_000_000])
    p.add_argument("--repeats", type=int, default=1)
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--partitions", type=int, default=12)
    p.add_argument("--seed", type=int, default=20261220)
    p.add_argument("--output", type=Path, default=Path("out/pipeline.json"))
    args = p.parse_args()
    if min(args.repeats, args.workers, args.partitions) < 1 or any(n <= 0 or n % (2 * POOL) for n in args.sizes):
        p.error("use positive settings and row counts divisible by 10,000")
    with tempfile.TemporaryDirectory() as tmp:
        spark = (SparkSession.builder.master(f"local[{args.workers}]").appName("brdocs-pipeline")
                 .config("spark.ui.enabled", "false").config("spark.ui.showConsoleProgress", "false")
                 .config("spark.sql.execution.arrow.maxRecordsPerBatch", "10000")
                 .config("spark.sql.shuffle.partitions", str(args.partitions))
                 .config("spark.sql.adaptive.enabled", "false")
                 .config("spark.sql.warehouse.dir", tmp).getOrCreate())
        try:
            run(spark, args)
        finally:
            spark.stop()


if __name__ == "__main__":
    main()
