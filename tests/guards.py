"""Independent SQL comparison, fail-closed policy tests and wire checks."""
from collections import Counter
import itertools
import random
import sqlite3
import subprocess
import unittest
from unittest.mock import patch

from brdocs import _bundled
from rattleblocks import audit_join, JoinAudit
from brdocs.guard import Blocklist, RULE, left_join_rows, password_policy


class Guards(unittest.TestCase):
    def test_cross_check_sql(self):
        rng = random.Random(20261220)
        data = []
        groups = []
        with sqlite3.connect(":memory:") as db:
            db.executescript("create table l(batch int, k int); create table r(batch int, k int);")
            for batch in range(256):
                left = rng.choices([None, 1, 2, 3, 4], k=rng.randrange(25))
                right = rng.choices([None, 2, 3, 4, 5], k=rng.randrange(25))
                db.executemany("insert into l values (?, ?)", [(batch, k) for k in left])
                db.executemany("insert into r values (?, ?)", [(batch, k) for k in right])
                freq = Counter(right)
                for key, count in Counter(left).items():
                    groups.append((count, freq[key] if key is not None else 0))
                    data.append((batch, key))
            oracle = {(b, k): (n, missing) for b, k, n, missing in db.execute(
                "select l.batch,l.k,count(*),sum(r.k is null) from l left join r "
                "on l.batch=r.batch and l.k=r.k group by l.batch,l.k")}
        actual = dict(zip(data, left_join_rows(groups, batch_size=127), strict=True))
        self.assertEqual({k: value[0] for k, value in oracle.items()}, actual)
        self.assertEqual(oracle, dict(zip(data, audit_join(groups, batch_size=127), strict=True)))

    def test_missing(self):
        limit = 2**32 - 1
        self.assertEqual(audit_join([(limit, 0), (0, 0), (limit, limit), (1, 1)]),
                         [JoinAudit(limit, limit), (0, 0), (limit*limit, 0), (1, 0)])
        self.assertEqual(audit_join([]), [])
        with patch("brdocs.guard.subprocess.run") as call:
            for line in (b"2", b"1|0|0", b"2|4294967296", b"-2|1", b"18446744073709551616|1"):
                call.return_value.stdout = line + b"\n"
                with self.assertRaises(RuntimeError):
                    audit_join([(1, 2)])

    def test_boundaries(self):
        limit = 2**32 - 1
        self.assertEqual(left_join_rows([(0, limit), (limit, 0), (limit, 1), (limit, limit)]),
                         [0, limit, limit, limit * limit])
        self.assertEqual(left_join_rows([]), [])
        for invalid in (-1, limit + 1, True, 0.5, None):
            with self.assertRaises(ValueError):
                left_join_rows([(1, invalid)])

    def test_policy(self):
        rows = list(itertools.product([0, 7, 8, 9, 14, 15, 16, 64, 2**32-1], (True, False), Blocklist))
        expected = [status == Blocklist.CLEAR and (n >= 15 or (mfa and n >= 8))
                    for n, mfa, status in rows]
        self.assertEqual(password_policy(rows, batch_size=11), expected)
        self.assertEqual(password_policy([]), [])
        with self.assertRaises(TypeError):
            password_policy([(15, True, "clear")])
        with self.assertRaises(ValueError):
            password_policy([("never send raw text", True, Blocklist.CLEAR)])
        with self.assertRaises(TypeError):
            password_policy([(8, 1, Blocklist.CLEAR)])

    def test_wire(self):
        exe = _bundled("brguard", RULE["sha256"])
        for mode, payload in [("join", b"1|4294967296\n"), ("policy", b"20|2|1\n"),
                              ("policy", b"15|1|1|0\n"), ("join", b"-1|1\n")]:
            self.assertEqual(subprocess.run([exe, mode], input=payload, capture_output=True).returncode, 2)
        self.assertEqual(subprocess.check_output([exe, "policy"], input=b"77|0|255\n"), b"0\n")

    @patch("brdocs.guard.subprocess.run")
    def test_bad_responses(self, mock):
        for result in (b"1", b"1\n0\n", b"-1\n", b"2\n"):
            mock.return_value.stdout = result
            with self.assertRaises(RuntimeError):
                password_policy([(15, False, Blocklist.CLEAR)])


if __name__ == "__main__":
    unittest.main()
