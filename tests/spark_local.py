"""Local integration test. Run with the wheel installed on driver and workers."""
import hashlib
from pathlib import Path
import tempfile

from pyspark.sql import SparkSession

from brdocs import __version__
from brdocs.spark import add_validation

BINARY = Path("out/brcheck").resolve()
# Only this local test uses a self-computed digest. Deployments pin an approved one.
SHA = hashlib.sha256(BINARY.read_bytes()).hexdigest()


def main(spark):
    rows = [
        (0, "100.000.987-44", "12.ABC.345/01DE-35", True, True),
        (1, "10000098745", "12abc34501de36", False, False),
        (2, None, "11222333000181", None, True),
        (3, "01234567890", None, True, None),
        (4, "00000000000", "12abc34501de35", False, True),
        (5, "10000098744\n10000098744", "", False, False),
        (6, "\r", "12.ABC.345/01DE-3A", False, False),
        (7, "100.000.987-44", "12.ABC.345/01DE-35", True, True),
    ]
    raw = spark.createDataFrame([r[:3] for r in rows], "id int, cpf string, cnpj string")
    source = raw.repartition(2, "id")
    args = dict(binary=BINARY, sha256=SHA)
    people = add_validation(source, "cpf", "cpf", **args)
    output = add_validation(people, "cnpj", "cnpj", **args)
    for df, col, digest, error in [
        (source, "id", SHA, TypeError),
        (people, "cpf", SHA, ValueError),
        (source, "cpf", "0" * 64, ValueError),
    ]:
        try:
            add_validation(df, col, "cpf", binary=BINARY, sha256=digest)
        except error:
            continue
        raise AssertionError("adapter failed to reject an invalid configuration")
    # Read a persisted snapshot in a separate plan with no Python UDF.
    with tempfile.TemporaryDirectory() as folder:
        path = folder + "/silver"
        output.write.parquet(path)
        saved = spark.read.parquet(path).orderBy("id").collect()
        assert len(saved) == len(rows)
        for row, expected in zip(saved, rows):
            assert (row.id, row.cpf, row.cnpj, row.cpf_valid, row.cnpj_valid) == expected
            for kind in ("cpf", "cnpj"):
                assert row[kind + "_rule"] == f"brdocs/{__version__}/{kind}/{SHA}"
    print(f"Spark {spark.version}: two partitions, Arrow batches, nullable decisions and snapshot passed")


if __name__ == "__main__":
    session = (SparkSession.builder.master("local[2]").appName("brdocs-test")
               .config("spark.ui.enabled", "false")
               .config("spark.sql.execution.arrow.maxRecordsPerBatch", "2")
               .config("spark.sql.shuffle.partitions", "2")
               .config("spark.sql.warehouse.dir", "/tmp/brdocs-test-warehouse")
               .getOrCreate())
    try:
        main(session)
    finally:
        session.stop()
