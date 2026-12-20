"""A scalar iterator Pandas UDF. Import Spark only when using the Spark adapter."""
import hashlib
import tempfile
from pathlib import Path
from typing import Iterator

from . import POLICY, RULES, __version__, _bundled, _check_kind, validate_many


def _verified_image(binary, expected):
    image = Path(binary).read_bytes()
    if not image or hashlib.sha256(image).hexdigest() != expected:
        raise ValueError("brcheck binary does not match the approved SHA-256")
    return image


def rule_id(kind, sha256=None):
    _check_kind(kind)
    if sha256 is None:
        sha256 = RULES[kind]["sha256"]
    return f"brdocs/{__version__}/{kind}/{sha256}"


def can_reuse(kind, incoming, previous, valid, rule, policy, *, sha256=None):
    """Build a Spark expression comparing a new STRING with a trusted prior row."""
    from pyspark.sql import functions as F
    _check_kind(kind)
    # Compare exact UTF-8 bytes even under case-insensitive string collations.
    same = F.encode(incoming, "UTF-8").eqNullSafe(F.encode(previous, "UTF-8"))
    return (same & (valid.isNull() == previous.isNull())
            & rule.eqNullSafe(F.lit(rule_id(kind, sha256)))
            & policy.eqNullSafe(F.lit(POLICY[kind])))


def add_validation(df, column: str, kind: str, *, binary=None, sha256=None):
    """Append a nullable decision, a build ID and a semantic policy ID."""
    import pandas as pd
    from pyspark.sql import functions as F
    from pyspark.sql.types import StringType

    _check_kind(kind)
    if not column or "." in column or "`" in column:
        raise ValueError("Pass a simple top-level column name")
    names = [name.casefold() for name in df.columns]
    if column not in df.columns or names.count(column.casefold()) != 1:
        raise ValueError("Expected one unambiguous input column")
    if not isinstance(df.schema[column].dataType, StringType):
        raise TypeError("The document column must be STRING at ingestion")
    valid, rule = column + "_valid", column + "_rule"
    policy = column + "_policy"
    if any(field.casefold() in names for field in (valid, rule, policy)):
        raise ValueError("Refusing to overwrite existing validation columns")

    # Only the driver reads the approved artifact. Ship its bytes in the closure.
    meta = RULES[kind]
    if sha256 is None:
        sha256 = meta["sha256"]
    image = _verified_image(_bundled(meta["executable"], sha256) if binary is None else binary, sha256)

    @F.pandas_udf("boolean")
    def decisions(batches: Iterator[pd.Series]) -> Iterator[pd.Series]:
        if hashlib.sha256(image).hexdigest() != sha256:
            raise RuntimeError("brcheck worker digest mismatch")
        with tempfile.TemporaryDirectory(prefix="brdocs-") as work:
            executable = Path(work) / "brcheck"
            executable.write_bytes(image)
            executable.chmod(0o700)
            for series in batches:
                values = (None if pd.isna(x) else x for x in series)
                flags = validate_many(kind, values, binary=executable)
                yield pd.Series(flags, dtype="boolean", index=series.index)

    return (df.withColumn(valid, decisions(df[column]))
            .withColumn(rule, F.lit(rule_id(kind, sha256)))
            .withColumn(policy, F.lit(POLICY[kind])))


def add_mega(df, column, draw, *, draw_id):
    """Score one contest per DataFrame. Keep draw identity and exact numbers with results."""
    import pandas as pd
    from pyspark.sql import functions as F
    from pyspark.sql.types import ArrayType, ByteType, ShortType, IntegerType, LongType
    from .mega import RULE, score_many, _wire

    if not isinstance(draw_id, str) or not draw_id.strip():
        raise ValueError("Supply a nonempty contest ID")
    names = [name.casefold() for name in df.columns]
    if (not column or "." in column or "`" in column or column not in df.columns
            or names.count(column.casefold()) != 1):
        raise ValueError("Expected one unambiguous top-level ticket column")
    dtype = df.schema[column].dataType
    if not isinstance(dtype, ArrayType) or not isinstance(dtype.elementType, (ByteType, ShortType, IntegerType, LongType)):
        raise TypeError("Tickets must be arrays of integers")
    if dtype.containsNull:
        # Arrow may convert nullable integer elements to floating point.
        # Preserve invalidity by replacing null elements with the forbidden wire value 0.
        values = F.transform(df[column], lambda x: F.coalesce(x, F.lit(0)))
    else:
        values = df[column]
    if any(name in names for name in ("mega", "mega_draw_id", "mega_draw", "mega_rule", "mega_policy")):
        raise ValueError("Refusing to overwrite Mega-Sena metadata")
    digest = RULE["sha256"]
    program = _bundled("brmega", digest)
    image = _verified_image(program, digest)
    score_many(draw, [], binary=program)
    numbers = sorted(map(int, draw))

    @F.pandas_udf("valid boolean, hits int, quadra int, quina int, sena int")
    def evaluate(batches: Iterator[pd.Series]) -> Iterator[pd.DataFrame]:
        if hashlib.sha256(image).hexdigest() != digest:
            raise RuntimeError("brmega worker digest mismatch")
        with tempfile.TemporaryDirectory(prefix="mega-") as work:
            exe = Path(work) / "brmega"
            exe.write_bytes(image)
            exe.chmod(0o700)
            for series in batches:
                rows = (None if row is None else list(row) for row in series)
                flags = score_many(numbers, rows, binary=exe)
                yield pd.DataFrame([row if row is not None else (None,) * 5 for row in flags],
                                   columns=["valid", "hits", "quadra", "quina", "sena"],
                                   index=series.index)

    return (df.withColumn("mega", evaluate(values))
            .withColumn("mega_draw_id", F.lit(draw_id))
            .withColumn("mega_draw", F.lit(_wire(numbers)))
            .withColumn("mega_policy", F.lit(RULE["policy"]))
            .withColumn("mega_rule", F.lit(f"brdocs/{__version__}/mega_sena/{digest}")))


def add_bank(df, *, reference_version, cpf="cpf", name="name", reference="reference_name",
             city="location", income="income_evidence"):
    """Append a findings mask after a trusted one-to-one reference join."""
    import pandas as pd
    from pyspark.sql import functions as F
    from pyspark.sql.types import BooleanType, StringType
    from .bank import RULE, _run

    if not isinstance(reference_version, str) or not reference_version.strip():
        raise ValueError("Supply a reference snapshot version")
    fields = [cpf, name, reference, city, income]
    names = [n.casefold() for n in df.columns]
    if len(set(fields)) != 5 or any(c not in df.columns or names.count(c.casefold()) != 1
                                   or "." in c or "`" in c for c in fields):
        raise ValueError("Expected five distinct top-level fields")
    if any(c in names for c in ("bank_findings", "bank_policy", "bank_rule", "bank_reference")):
        raise ValueError("Refusing to overwrite bank results")
    if any(not isinstance(df.schema[c].dataType, StringType) for c in fields[:4]) or not isinstance(
            df.schema[income].dataType, BooleanType):
        raise TypeError("Use four strings and an income evidence boolean")
    data = [F.coalesce(df[c], F.lit("")) for c in fields[:4]]
    malformed = F.exists(F.array(*data), lambda x: x.rlike(r"[|\r\n]"))
    line = F.when(malformed, F.lit("")).otherwise(
        F.concat_ws("|", *data, F.when(df[income], "1").otherwise("0")))
    digest = RULE["sha256"]
    image = _verified_image(_bundled("brdata", digest), digest)

    @F.pandas_udf("int")
    def findings(batches: Iterator[pd.Series]) -> Iterator[pd.Series]:
        if hashlib.sha256(image).hexdigest() != digest:
            raise RuntimeError("brdata worker digest mismatch")
        with tempfile.TemporaryDirectory(prefix="bank-") as work:
            exe = Path(work) / "brdata"
            exe.write_bytes(image)
            exe.chmod(0o700)
            for series in batches:
                yield pd.Series(_run(exe, series.tolist()), dtype="int32", index=series.index)

    return (df.withColumn("bank_findings", findings(line))
            .withColumn("bank_reference", F.lit(reference_version))
            .withColumn("bank_policy", F.lit(RULE["policy"]))
            .withColumn("bank_rule", F.lit(f"brdocs/{__version__}/bank_pf/{digest}")))


def add_allocation(df, opening="opening", residual="residual", periods="periods"):
    """Return a compact principal plan. Inputs are signed Spark integer columns."""
    import pandas as pd
    from pyspark.sql import functions as F
    from pyspark.sql.types import ByteType, ShortType, IntegerType, LongType
    from .finance import RULE, _run

    names = [c.casefold() for c in df.columns]
    inputs = (opening, residual, periods)
    if any(c in names for c in ("allocation", "allocation_rule", "allocation_policy")):
        raise ValueError("Refusing to overwrite allocation metadata")
    for c in inputs:
        if c not in df.columns or names.count(c.casefold()) != 1 or "." in c or "`" in c:
            raise ValueError("Expected unambiguous top-level fields")
        if not isinstance(df.schema[c].dataType, (ByteType, ShortType, IntegerType, LongType)):
            raise TypeError("Use integer minor units and integer periods")
    line = F.concat_ws("|", *(F.coalesce(df[c].cast("string"), F.lit("")) for c in inputs))
    digest = RULE["sha256"]
    image = _verified_image(_bundled("brmoney", digest), digest)

    @F.pandas_udf("base long, extra long")
    def calculate(batches: Iterator[pd.Series]) -> Iterator[pd.DataFrame]:
        if hashlib.sha256(image).hexdigest() != digest:
            raise RuntimeError("brmoney worker digest mismatch")
        with tempfile.TemporaryDirectory(prefix="allocation-") as work:
            exe = Path(work) / "brmoney"
            exe.write_bytes(image)
            exe.chmod(0o700)
            for series in batches:
                plans = list(_run(exe, series.tolist()))
                yield pd.DataFrame({key: pd.array([getattr(p, key) if p else None for p in plans],
                                                   dtype="Int64") for key in ("base", "extra")},
                                   index=series.index)

    return (df.withColumn("allocation", calculate(line))
            .withColumn("allocation_policy", F.lit(RULE["policy"]))
            .withColumn("allocation_rule", F.lit(f"brdocs/{__version__}/allocation/{digest}")))


def left_join_impact(left, right, key, *, coverage=False):
    """Return one projection per distinct left key under ordinary SQL equality."""
    from decimal import Decimal
    import pandas as pd
    from pyspark.sql import functions as F
    from pyspark.sql.types import ByteType, ShortType, IntegerType, LongType, StringType
    from .guard import RULE, _compute

    if type(coverage) is not bool:
        raise TypeError("coverage must be a boolean")
    if not isinstance(key, str) or not key or "." in key or "`" in key:
        raise ValueError("Expected one top-level key")
    for frame in (left, right):
        if key not in frame.columns or [c.casefold() for c in frame.columns].count(key.casefold()) != 1:
            raise ValueError("Both inputs must have an unambiguous key with the same name")
    kind = left.schema[key].dataType
    if kind != right.schema[key].dataType or not isinstance(
            kind, (ByteType, ShortType, IntegerType, LongType, StringType)):
        raise TypeError("Use identical integer or string key types on both sides")

    # Aggregate first. Right-only groups cannot change the left result.
    lhs = left.select(left[key].alias("join_key")).groupBy("join_key").agg(
        F.count(F.lit(1)).alias("left_rows"))
    rhs = right.select(right[key].alias("join_key")).filter(F.col("join_key").isNotNull())
    rhs = rhs.groupBy("join_key").agg(F.count(F.lit(1)).alias("right_matches"))
    counts = lhs.join(rhs, "join_key", "left").fillna(0, subset=["right_matches"])
    digest = RULE["sha256"]
    image = _verified_image(_bundled("brguard", digest), digest)

    @F.pandas_udf("projected_rows decimal(20,0), unmatched_rows long")
    def project(batches: Iterator[tuple[pd.Series, pd.Series]]) -> Iterator[pd.DataFrame]:
        if hashlib.sha256(image).hexdigest() != digest:
            raise RuntimeError("brguard worker digest mismatch")
        with tempfile.TemporaryDirectory(prefix="brguard-") as work:
            exe = Path(work) / "brguard"
            exe.write_bytes(image)
            exe.chmod(0o700)
            for a, b in batches:
                groups = zip(a.tolist(), b.tolist(), strict=True)
                values = list(_compute(groups, "audit", 10000, exe))
                yield pd.DataFrame({
                    "projected_rows": [Decimal(row.projected_rows) for row in values],
                    "unmatched_rows": [row.unmatched_rows for row in values],
                }, index=a.index)

    result = (counts.withColumn("_audit", project("left_rows", "right_matches"))
              .withColumn("projected_rows", F.col("_audit.projected_rows"))
              .withColumn("extra_rows", F.col("projected_rows") - F.col("left_rows"))
              .withColumn("join_policy", F.lit(RULE["policy"]))
              .withColumn("join_rule", F.lit(f"brdocs/{__version__}/left_join/{digest}")))
    if coverage:
        result = (result.withColumn("unmatched_rows", F.col("_audit.unmatched_rows"))
                  .withColumn("coverage_policy", F.lit(RULE["coverage_policy"])))
    return result.drop("_audit")
