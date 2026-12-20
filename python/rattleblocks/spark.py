"""PySpark adapters. Importing this module does not start Spark."""
from brdocs.spark import (
    add_allocation, add_bank, add_mega, add_validation, can_reuse, left_join_impact, rule_id,
)

__all__ = [
    "reconcile_frames", "run_pipeline",
    "add_allocation", "add_bank", "add_mega", "add_validation",
    "can_reuse", "left_join_impact", "rule_id",
]


def _columns(frame, names):
    folded = [c.casefold() for c in frame.columns]
    for name in names:
        if name not in frame.columns or folded.count(name.casefold()) != 1:
            raise ValueError(f"Expected exactly one column named {name}")


def _totals(frame, plan):
    from pyspark.sql import functions as F
    from pyspark.sql.types import ByteType, IntegerType, LongType, ShortType, StringType
    from .pipeline import _LIMIT

    _columns(frame, [plan.partition, plan.cents])
    if (not isinstance(frame.schema[plan.partition].dataType, StringType)
            or not isinstance(frame.schema[plan.cents].dataType, (ByteType, ShortType, IntegerType, LongType))):
        raise TypeError("Use STRING partition labels and integer cents")
    base = frame.select(frame[plan.partition].alias("_label"), frame[plan.cents].alias("_amount"))
    groups = base.groupBy("_label").agg(
        F.count("*").alias("_n"), F.count("_amount").alias("_present"),
        F.sum(F.col("_amount").cast("decimal(38,0)")).alias("_total"))
    # Only bounded summaries cross to Python. Reject partial or truncated batches.
    rows = groups.limit(_LIMIT + 1).collect()
    if len(rows) > _LIMIT:
        raise ValueError("At most 10,000 distinct reconciliation partitions")
    totals = {}
    for label, count, present, total in rows:
        if not label or count != present or total is None:
            raise ValueError("Missing label, null amount or overflow")
        totals[label] = (count, int(total))
    return totals


def reconcile_frames(source, target, *, partition, cents):
    """Collect up to 10,000 partition summaries per side and return only mismatches."""
    from .pipeline import Pipeline, _compare
    plan = Pipeline(partition=partition, cents=cents)
    return _compare(_totals(source, plan), _totals(target, plan))


def run_pipeline(plan, source, target, reference=None):
    """Evaluate a Pipeline against immutable Spark inputs. Returns a local Report."""
    from pyspark.sql import functions as F
    from pyspark.sql.types import StringType
    from .pipeline import Pipeline, _compare

    if not isinstance(plan, Pipeline):
        raise TypeError("Expected a Pipeline")
    if (reference is None) != (plan.join_key is None):
        raise ValueError("Supply a reference exactly when join_key is configured")
    before = _totals(source, plan)
    after = _totals(target, plan)
    n = sum(count for count, _ in before.values())
    invalid = missing = extra = 0
    if plan.documents:
        checked = source
        counts = []
        for field, kind in plan.documents:
            checked = add_validation(checked, field, kind)
            counts.append(F.count(F.when(~F.coalesce(F.col(field + "_valid"), F.lit(False)), 1)))
        invalid = sum(checked.agg(*counts).first())
    if plan.join_key:
        for frame in (source, reference):
            _columns(frame, [plan.join_key])
            if not isinstance(frame.schema[plan.join_key].dataType, StringType):
                raise TypeError("Use STRING lookup keys")
        impact = left_join_impact(source, reference, plan.join_key, coverage=True)
        totals = impact.agg(F.sum("unmatched_rows"), F.sum("extra_rows")).first()
        if n and any(v is None for v in totals):
            raise ValueError("Missing join totals")
        missing, extra = (int(v or 0) for v in totals)
    return plan._finish(n, invalid, missing, extra, _compare(before, after))
