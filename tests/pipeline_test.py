"""Independent examples, SQLite aggregation and composition boundaries."""
from itertools import product
from pathlib import Path
import random
import sqlite3
import subprocess
import unittest
from unittest.mock import patch

from brdocs import RULES, _bundled
from rattleblocks import Difference, Pipeline, reconcile_many


class PipelineTests(unittest.TestCase):
    def test_old_join_definition_is_frozen(self):
        spec = Path(__file__).resolve().parents[1] / "rattle/extra/guard/specs/Lib.antt"
        old = "abbrev pub outputRows : ℕ → ℕ → ℕ\noutputRows left right = left * cond (eqb right 0) 1 right"
        self.assertIn(old, spec.read_text())

    def test_codes(self):
        limit = 2**63
        inputs = list(product([0, 2**64-1], [-limit, -1, 0, limit-1], [0, 2**64-1], [-limit, -1, 0, limit-1]))
        self.assertEqual(reconcile_many(inputs), [(n != m) + 2*(a != b) for n, a, m, b in inputs])
        self.assertEqual(reconcile_many([]), [])
        for row in [(-1, 0, 0, 0), (0, limit, 0, 0), (0, 0, 0, -limit-1), (True, 0, 0, 0),
                    (0, None, 0, 0), (0, 0, 0, 0.5), (0, 0, 2**64, 0)]:
            with self.assertRaises(ValueError):
                reconcile_many([row])

    def test_all_gate_inputs(self):
        exe = _bundled("brguard", RULES["reconcile"]["sha256"])
        cases = list(product([0, 1, 2**64-1], repeat=5))
        raw = "".join("|".join(map(str, row))+"\n" for row in cases).encode()
        replies = subprocess.check_output([exe, "gate"], input=raw).splitlines()
        self.assertEqual(replies, [b"1" if row[0] and not any(row[1:]) else b"0" for row in cases])
        for payload in [b"1|0|0|0\n", b"1|0|0|0|0|0\n", b"-1|0|0|0|0\n"]:
            self.assertEqual(subprocess.run([exe, "gate"], input=payload).returncode, 2)

    def test_compose(self):
        spec = dict(partition="day", cents="value", join_key="k")
        checks = {"p":"cpf", "c":"cnpj"}
        plan = Pipeline(documents=checks, **spec)
        self.assertEqual(plan.plan_id, Pipeline(documents=dict(reversed(list(checks.items()))), **spec).plan_id)
        checks.clear()
        self.assertNotEqual(plan.plan_id, Pipeline(**spec).plan_id)
        row = dict(k="x", p="10000098744", c="12.ABC.345/01DE-35", day="Mon", value=50)
        ref = [{"k":"x"}]
        self.assertTrue(plan.run([row], [row], ref).passed)
        self.assertFalse(plan.run([], [], []).passed)
        self.assertEqual(plan.run([dict(row, p=None, c="bad")], [row], ref).invalid_fields, 2)
        self.assertEqual(plan.run([row], [row], ref * 2).extra_rows, 1)
        self.assertEqual(plan.run([dict(row, k=None)], [row], [{"k":None}]).unmatched_rows, 1)
        self.assertEqual(plan.run([row], [dict(row, day="Tue")], ref).mismatches[0].reason, 3)
        with self.assertRaises(ValueError):
            plan.run([row], [row])
        with self.assertRaises(ValueError):
            Pipeline(**spec, documents={"p":"bad"})

    def test_sql_partitions(self):
        plan = Pipeline(partition="k", cents="v")
        rng = random.Random(20261220)
        with sqlite3.connect(":memory:") as db:
            db.execute("create table amounts (side int, k text, v int)")
            for _ in range(100):
                db.execute("delete from amounts")
                batches = [[dict(k=rng.choice("abcd"), v=rng.randint(-3,3))
                            for _ in range(rng.randrange(12))] for _ in range(2)]
                db.executemany("insert into amounts values(?,?,?)",
                               [(side, x["k"], x["v"]) for side, batch in enumerate(batches) for x in batch])
                expected = list(db.execute("""
                    select k, sum(side=0), sum(iif(side=0,v,0)), sum(side=1), sum(iif(side=1,v,0))
                    from amounts group by k
                    having sum(side=0) <> sum(side=1) or sum(iif(side=0,v,-v)) <> 0 order by k
                """))
                report = plan.run(*batches)
                self.assertEqual([r[:-1] for r in report.mismatches], expected)
                self.assertEqual(report.passed, bool(batches[0]) and not expected)

    def test_limits_and_counterexample(self):
        plan = Pipeline(partition="k", cents="v")
        before = [dict(k="A", v=1), dict(k="A", v=4)]
        after = [dict(k="A", v=2), dict(k="A", v=3)]
        self.assertTrue(plan.run(before, after).passed)
        for rows in [[dict(k=None, v=0)], [dict(k="A", v=None)], [dict(k="A", v=2**62)]*2,
                     [dict(k=str(i), v=0) for i in range(10001)]]:
            with self.assertRaises(ValueError):
                plan.run(rows, before)

    @patch("rattleblocks.pipeline.subprocess.run")
    def test_protocol(self, run):
        for data in [b"", b"0", b"0\n1\n", b"4\n"]:
            run.return_value.stdout = data
            with self.assertRaises(RuntimeError):
                reconcile_many([(0,0,0,0)])


if __name__ == "__main__":
    unittest.main()
