"""Compose document checks, a mandatory lookup and partition reconciliation."""
from collections import Counter
from dataclasses import dataclass
from enum import IntFlag
import hashlib
from itertools import islice
import json
import re
import subprocess
from typing import NamedTuple

from brdocs import POLICY, RULES, __version__, _bundled, validate_many
from brdocs.guard import audit_join

_RULE = RULES["reconcile"]
_LIMIT = 10_000
_SIGN = 1 << 63


class Difference(IntFlag):
    MATCH = 0
    ROWS = 1
    CENTS = 2


class Mismatch(NamedTuple):
    partition: str
    source_rows: int
    source_cents: int
    target_rows: int
    target_cents: int
    reason: Difference


class Report(NamedTuple):
    passed: bool
    rows: int
    invalid_fields: int
    unmatched_rows: int
    extra_rows: int
    mismatches: tuple[Mismatch, ...]
    plan_id: str
    build: str


def _uint(n):
    if type(n) is not int or not 0 <= n < 2**64:
        raise ValueError("Counts must be unsigned 64-bit integers")
    return n


def _amount(n):
    if type(n) is not int or not -_SIGN <= n < _SIGN:
        raise ValueError("Use signed 64-bit integer cents")
    return n


def _call(mode, rows):
    path = _bundled("brguard", _RULE["sha256"])
    data = "".join("|".join(map(str, row)) + "\n" for row in rows).encode("ascii")
    output = subprocess.run([path, mode], input=data, capture_output=True, timeout=60, check=True)
    lines = output.stdout.split(b"\n")
    allowed = (b"0", b"1") if mode == "gate" else (b"0", b"1", b"2", b"3")
    if lines.pop() or len(lines) != len(rows) or any(line not in allowed for line in lines):
        raise RuntimeError("Invalid reconciliation response")
    return [int(line) for line in lines]


def reconcile_many(summaries):
    """Compare (source rows, source cents, target rows, target cents) in order."""
    result = []
    iterator = iter(summaries)
    while batch := list(islice(iterator, _LIMIT)):
        encoded = [(_uint(n), _amount(a) + _SIGN, _uint(m), _amount(b) + _SIGN)
                   for n, a, m, b in batch]
        result.extend(map(Difference, _call("reconcile", encoded)))
    return result


def _compare(source, target):
    keys = sorted(source.keys() | target.keys())
    if len(keys) > _LIMIT:
        raise ValueError("At most 10,000 distinct reconciliation partitions")
    rows = [(*source.get(k, (0, 0)), *target.get(k, (0, 0))) for k in keys]
    flags = reconcile_many(rows)
    return tuple(Mismatch(k, *row, flag) for k, row, flag in zip(keys, rows, flags, strict=True) if flag)


def _accumulate(totals, row, plan):
    key = row[plan.partition]
    if not isinstance(key, str) or not key:
        raise ValueError("Partition labels must be nonempty strings")
    n, a = totals.get(key, (0, 0))
    totals[key] = (n + 1, a + _amount(row[plan.cents]))
    if len(totals) > _LIMIT:
        raise ValueError("At most 10,000 distinct reconciliation partitions")


def _key(value):
    if value is not None and type(value) is not str:
        raise TypeError("Pipeline lookup keys must be strings or None")
    return value


@dataclass(frozen=True, init=False)
class Pipeline:
    """A versioned plan. Always compare partitions, optionally require documents and a lookup."""
    partition: str
    cents: str
    documents: tuple[tuple[str, str], ...]
    join_key: str | None

    def __init__(self, *, partition, cents, documents=None, join_key=None):
        checks = {} if documents is None else documents
        if not isinstance(checks, dict) or any(kind not in POLICY for kind in checks.values()):
            raise ValueError("Map source columns to string rule IDs")
        columns = [partition, cents, *checks]
        if join_key is not None and join_key not in checks:
            columns.append(join_key)
        if any(type(c) is not str or not re.fullmatch("[A-Za-z_][A-Za-z_0-9]*", c) for c in columns):
            raise ValueError("Use simple, top-level column names")
        if len({c.lower() for c in columns}) != len(columns):
            raise ValueError("Use distinct columns for each role")
        object.__setattr__(self, "partition", partition)
        object.__setattr__(self, "cents", cents)
        object.__setattr__(self, "documents", tuple(sorted(checks.items())))
        object.__setattr__(self, "join_key", join_key)

    @property
    def plan_id(self):
        policies = [(field, RULES[kind]["policy"]) for field, kind in self.documents]
        lookup = None
        if self.join_key:
            join = RULES["left_join"]
            lookup = [self.join_key, join["policy"], join["coverage_policy"]]
        definition = [self.partition, self.cents, policies, lookup, _RULE["policy"], _RULE["gate_policy"]]
        digest = hashlib.sha256(json.dumps(definition, separators=(",", ":")).encode()).hexdigest()
        return "rattleblocks/pipeline/v1/" + digest

    def _finish(self, rows, invalid, missing, extra, mismatches):
        facts = tuple(map(_uint, (rows, invalid, missing, extra, len(mismatches))))
        passed = bool(_call("gate", [facts])[0])
        return Report(passed, rows, invalid, missing, extra, mismatches, self.plan_id, __version__)

    def run(self, source, target, reference=None):
        """Evaluate iterables of dictionaries. Only partition labels appear in mismatches."""
        if (reference is None) != (self.join_key is None):
            raise ValueError("Supply a reference exactly when join_key is configured")
        left, right = Counter(), Counter()
        before, after = {}, {}
        rows = invalid = missing = extra = 0
        stream = iter(source)
        while batch := list(islice(stream, _LIMIT)):
            rows += len(batch)
            for field, kind in self.documents:
                flags = validate_many(kind, (row[field] for row in batch))
                invalid += sum(value is not True for value in flags)
            for row in batch:
                _accumulate(before, row, self)
                if self.join_key:
                    left[_key(row[self.join_key])] += 1
        if self.join_key:
            for row in reference:
                key = _key(row[self.join_key])
                if key is not None and key in left:
                    right[key] += 1
            groups = iter(left.items())
            while part := list(islice(groups, _LIMIT)):
                audits = audit_join((n, right[key]) for key, n in part)
                for (_, n), audit in zip(part, audits, strict=True):
                    missing += audit.unmatched_rows
                    extra += audit.projected_rows - n
        for row in target:
            _accumulate(after, row, self)
        return self._finish(rows, invalid, missing, extra, _compare(before, after))
