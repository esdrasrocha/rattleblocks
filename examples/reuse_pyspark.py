"""Run two synthetic deliveries locally and reuse decisions from a Parquet snapshot."""
from pathlib import Path
from tempfile import TemporaryDirectory

from pyspark.sql import SparkSession, functions as F

from rattleblocks.spark import add_validation, can_reuse


def run(spark, folder):
    initial = spark.createDataFrame(
        [(1, "100.000.987-44", "12.ABC.345/01DE-35"),
         (2, "10000098745", "12abc34501de36"),
         (3, None, "11.222.333/0001-81")],
        "event_id long, cpf string, cnpj string",
    )
    checked = add_validation(add_validation(initial, "cpf", "cpf"), "cnpj", "cnpj")
    snapshot = str(folder / "first")
    checked.write.parquet(snapshot)
    previous = spark.read.parquet(snapshot)
    assert [tuple(row) for row in previous.orderBy("event_id").select("cpf_valid", "cnpj_valid").collect()] == [
        (True, True), (False, False), (None, True),
    ]

    # The snapshot has exactly one decision per event. Reuse both passes and rejections.
    incoming = spark.createDataFrame(
        [(1, "100.000.987-44"), (2, "10000098745"), (3, "01234567890"), (4, "00000000000")],
        "event_id long, new_cpf string",
    )
    joined = incoming.join(previous, "event_id", "left")
    eligible = can_reuse("cpf", F.col("new_cpf"), F.col("cpf"), F.col("cpf_valid"),
                         F.col("cpf_rule"), F.col("cpf_policy"))
    columns = ["event_id", "cpf", "cpf_valid", "cpf_rule", "cpf_policy"]
    hits = joined.filter(eligible).select(*columns)
    misses = joined.filter(~eligible).select("event_id", F.col("new_cpf").alias("cpf"))
    fresh = add_validation(misses, "cpf", "cpf")
    second = str(folder / "second")
    (hits.withColumn("reused", F.lit(True))
     .unionByName(fresh.withColumn("reused", F.lit(False))).write.parquet(second))
    updated = spark.read.parquet(second)
    results = updated.orderBy("event_id").select("event_id", "cpf_valid", "reused").collect()
    assert [tuple(row) for row in results] == [
        (1, True, True), (2, False, True), (3, True, False), (4, False, False),
    ]
    print("event_id | cpf_valid | reused")
    for row in results:
        print(f"{row.event_id:8} | {str(row.cpf_valid):9} | {row.reused}")

    # Add only the newly evaluated decisions to history. Preserve earlier results.
    first = previous.select(*columns).withColumn("decision_version", F.lit(1))
    changes = updated.filter(~F.col("reused")).select(*columns).withColumn("decision_version", F.lit(2))
    history = first.unionByName(changes)
    assert [(r.event_id, r.decision_version, r.cpf_valid)
            for r in history.orderBy("event_id", "decision_version").collect()] == [
        (1, 1, True), (2, 1, False), (3, 1, None), (3, 2, True), (4, 2, False),
    ]
    print("Reused 2 decisions, evaluated 2 inputs, kept 5 history entries.")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        session = (SparkSession.builder.master("local[2]").appName("brdocs-reuse")
                   .config("spark.ui.enabled", "false")
                   .config("spark.sql.shuffle.partitions", "2")
                   .config("spark.sql.warehouse.dir", str(Path(tmp) / "warehouse"))
                   .getOrCreate())
        try:
            run(session, Path(tmp))
        finally:
            session.stop()
