"""Local integration test. Run with the wheel installed on driver and workers."""
import hashlib
import tempfile

from pyspark.sql import SparkSession

from brdocs import POLICY, RELEASE_SHA256, __version__, _bundled
from brdocs.spark import add_allocation, add_bank, add_mega, add_validation, can_reuse, rule_id
from pyspark.sql import functions as F

BINARY = _bundled()
# Only this local test uses a self-computed digest. Deployments pin an approved one.
SHA = hashlib.sha256(BINARY.read_bytes()).hexdigest()


def main(spark):
    from spark_join import main as check_join
    check_join(spark)
    from spark_pipeline import main as check_pipeline
    check_pipeline(spark)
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
    people = add_validation(source, "cpf", "cpf", **({} if SHA == RELEASE_SHA256 else args))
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
                assert row[kind + "_policy"] == POLICY[kind]
    build, policy = rule_id("cnpj"), POLICY["cnpj"]
    value = "12abc34501de35"
    bad = "12abc34501de36"
    checks = [
        (value, value, True, build, policy, True),
        (bad, bad, False, build, policy, True),
        (None, None, None, build, policy, True),
        (None, None, None, None, None, False),
        (value, value.upper(), True, build, policy, False),
        (bad, value, True, build, policy, False),
        (None, value, True, build, policy, False),
        (value, None, None, build, policy, False),
        (value, value, None, build, policy, False),
        (None, None, False, build, policy, False),
        (value, value, True, build, "brdocs/cnpj/v2", False),
        (value, value, True, build, None, False),
        (value, value, True, None, policy, False),
        (value, value, True, rule_id("cnpj", "0" * 64), policy, False),
        (value, value, True, build.replace(__version__, "0.0.1"), policy, False),
        (value, value, True, rule_id("cpf"), policy, False),
    ]
    data = spark.createDataFrame(checks, "incoming string, prior string, flag boolean, "
                                        "build string, policy string, expected boolean")
    eligible = can_reuse("cnpj", data.incoming, data.prior, data.flag, data.build, data.policy)
    assert not data.filter(~eligible.eqNullSafe(F.col("expected"))).collect()
    print(f"{len(checks)} decision reuse cases passed")
    draw = [6, 5, 4, 3, 2, 1]
    tickets = spark.createDataFrame(
        [(1, draw), (2, draw + [7]), (3, [1] * 6), (4, None), (5, draw + [None]),
         (6, [20, 21, 22, 23, 24, 25]), (7, list(range(1, 21)))],
        "id int, numbers array<int>")
    scored = add_mega(tickets, "numbers", draw, draw_id="demo-1")
    results = scored.orderBy("id").collect()
    assert [tuple(r.mega) for r in results] == [
        (True, 6, 0, 0, 1), (True, 6, 0, 6, 1), (False, None, None, None, None),
        (None,) * 5, (False, None, None, None, None), (True, 0, 0, 0, 0),
        (True, 6, 1365, 84, 1)]
    assert all(r.mega_draw == "010203040506" and r.mega_draw_id == "demo-1"
               and r.mega_policy == "brdocs/mega_sena/v1" for r in results)
    print("Mega-Sena batch, nulls and draw identity passed")
    from quality import file_rows, invoice
    fields = ["ibge", "nfe", "cnab240", "gtin", "isbn13"]
    valid = ("41:4106902", invoice(), "".join(file_rows()), "4006381333931", "9780306406157")
    batch = spark.createDataFrame([valid, ("x",)*5, (None,)*5], fields)
    for field in fields:
        batch = add_validation(batch, field, field)
    for row in batch.collect():
        for field in fields:
            expected = None if row[field] is None else row[field] != "x"
            assert row[field + "_valid"] == expected and row[field + "_rule"] == rule_id(field)
    sample = spark.createDataFrame([
        (1, "10000098744", "Example Name", "Example Name", "41:4106902", True),
        (2, "10000098745", "Example", "Example Name", "42:4106902", False),
        (3, None, None, None, None, None),
        (4, "10000098744", "A|B", "A", "41:4106902", True)],
        "id int, cpf string, name string, reference_name string, location string, income_evidence boolean")
    screened = add_bank(sample, reference_version="test-v1")
    assert [r.bank_findings for r in screened.orderBy("id").collect()] == [0, 57, 55, 64]
    print("Bank checks and five additional scalar validators passed")
    money = spark.createDataFrame([(1, 10000, 0, 3), (2, 10000, 1000, 7), (3, 1, 2, 5),
                                   (4, 2**63-1, 0, 1), (5, None, 0, 1), (6, -1, 0, 1)],
                                  ["id", "opening", "residual", "periods"])
    assert [tuple(r.allocation) for r in add_allocation(money).orderBy("id").collect()] == [
        (3333, 1), (1285, 5), (None, None), (2**63-1, 0), (None, None), (None, None)]
    print("Integer allocation with nulls and large amounts passed")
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
