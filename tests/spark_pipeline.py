"""Cross-check the distributed plan against identical Python input."""
from rattleblocks import Pipeline
from rattleblocks.spark import reconcile_frames, run_pipeline


def main(spark):
    plan = Pipeline(partition="day", cents="cents", documents={"person": "cpf", "firm": "cnpj"},
                    join_key="customer")
    rows = [("Mon", 125, "A", "10000098744", "12.ABC.345/01DE-35"),
            ("Tue", -25, "B", "10000098744", "11222333000181")]
    source = spark.createDataFrame(rows, "day string, cents long, customer string, person string, firm string")
    target = source.select("day", "cents")
    reference = spark.createDataFrame([("A",), ("B",)], "customer string")
    assert run_pipeline(plan, source, target, reference).passed
    damaged = spark.createDataFrame([("Mon", 125, "A", None, "11222333000182"),
                                     ("Tue", -25, None, "10000098744", "11222333000181")], source.schema)
    changed = spark.createDataFrame([("Mon", 124), ("Tue", -24)], target.schema)
    duplicates = spark.createDataFrame([("A",), ("A",), (None,)], reference.schema)
    report = run_pipeline(plan, damaged, changed, duplicates)
    assert report == plan.run(*[[r.asDict() for r in df.collect()] for df in (damaged, changed, duplicates)])
    assert not report.passed and report.invalid_fields == 2
    assert (report.extra_rows, report.unmatched_rows, len(report.mismatches)) == (1, 1, 2)
    assert len(reconcile_frames(target, target.limit(0), partition="day", cents="cents")) == 2
    try:
        reconcile_frames(target, spark.createDataFrame([("Mon", None)], target.schema),
                         partition="day", cents="cents")
    except ValueError:
        pass
    else:
        raise AssertionError("Null amount was silently ignored")
    print("Python and PySpark pipelines agree on document, lookup and reconciliation failures")
