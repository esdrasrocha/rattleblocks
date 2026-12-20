"""Run this on an isolated local Spark session or import main into tests/spark_local.py."""
from rattleblocks.spark import left_join_impact


def main(spark):
    left = spark.createDataFrame([(1, 10000), (1, 5000), (2, 8000), (None, 700), (3, 100)],
                                 "k int, cents long")
    right = spark.createDataFrame([(1,), (1,), (3,), (None,), (None,), (4,), (4,)], "k int")
    impact = left_join_impact(left, right, "k").collect()
    summary = {r.join_key: (r.left_rows, r.right_matches, int(r.projected_rows), int(r.extra_rows))
               for r in impact}
    assert summary == {1: (2, 2, 4, 2), 2: (1, 0, 1, 0), 3: (1, 1, 1, 0), None: (1, 0, 1, 0)}
    assert sum(r.projected_rows for r in impact) == left.join(right, "k", "left").count() == 7
    assert all(r.join_policy == "brdocs/left_join/v1" for r in impact)
    assert "unmatched_rows" not in impact[0].asDict()
    audited = left_join_impact(left, right, "k", coverage=True).collect()
    assert {r.join_key: r.unmatched_rows for r in audited} == {1: 0, 2: 1, 3: 0, None: 1}
    assert all(r.coverage_policy == "brdocs/left_join/coverage/v1" for r in audited)
    assert sum(r.unmatched_rows for r in audited) == left.join(right, "k", "left_anti").count()
    assert not left_join_impact(left.limit(0), right, "k").collect()
    safe = left_join_impact(left, right.dropDuplicates(["k"]), "k").collect()
    assert sum(r.extra_rows for r in safe) == 0
    assert sum(r.projected_rows for r in safe) == len(left.collect())
    try:
        left_join_impact(left, right.selectExpr("cast(k as string) as k"), "k")
    except TypeError:
        pass
    else:
        raise AssertionError("Implicit key coercion must be rejected")
    print("Left join projections, NULL keys, empty input and duplicate groups passed")
