"""A scalar iterator Pandas UDF. Import Spark only when using the Spark adapter."""
import hashlib
import tempfile
from pathlib import Path
from typing import Iterator

from . import __version__, _check_kind, validate_many


def _verified_image(binary, expected):
    image = Path(binary).read_bytes()
    if not image or hashlib.sha256(image).hexdigest() != expected:
        raise ValueError("brcheck binary does not match the approved SHA-256")
    return image


def add_validation(df, column: str, kind: str, *, binary, sha256: str):
    """Append <column>_valid and <column>_rule without replacing existing fields."""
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
    if valid.casefold() in names or rule.casefold() in names:
        raise ValueError("Refusing to overwrite existing validation columns")

    # Only the driver reads the approved artifact. Ship its bytes in the closure.
    image = _verified_image(binary, sha256)
    rule_id = f"brdocs/{__version__}/{kind}/{sha256}"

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

    return df.withColumn(valid, decisions(df[column])).withColumn(rule, F.lit(rule_id))
