"""Run against the release wheel or PYTHONPATH=python after ./lab test."""
import hashlib
import unittest
from unittest.mock import patch

from brdocs import __version__, _bundled, catalog, POLICY, RELEASE_SHA256
from brdocs.mega import INVALID, Score, score_many

DRAW = [1, 2, 3, 4, 5, 6]


class Integration(unittest.TestCase):
    def test_catalog(self):
        manifest = catalog()
        self.assertEqual(manifest["package"], __version__)
        self.assertEqual(set(manifest["rules"]), set(POLICY) | {"mega_sena", "bank_pf", "allocation", "left_join", "password_policy", "reconcile"})
        for name, item in manifest["rules"].items():
            if name in POLICY:
                self.assertEqual(item["policy"], POLICY[name])
                if name in ("cpf", "cnpj"):
                    self.assertEqual(item["sha256"], RELEASE_SHA256)
            exe = _bundled(item["executable"], item["sha256"])
            self.assertEqual(hashlib.sha256(exe.read_bytes()).hexdigest(), item["sha256"])

    def test_rows(self):
        tickets = [None, [], DRAW[::-1], DRAW + [7], list(range(20, 40)),
                   [1, 2, 3, 4, 5, True], [1, 2, 3, 4, 5, 1], [0] + DRAW,
                   list(range(1, 21)), [1, 2, 3, 4, 5, 61], DRAW + [None]]
        self.assertEqual(score_many(DRAW, tickets, batch_size=3),
                         [None, INVALID, Score(True, 6, 0, 0, 1), Score(True, 6, 0, 6, 1),
                          Score(True, 0, 0, 0, 0), INVALID, INVALID, INVALID,
                          Score(True, 6, 1365, 84, 1), INVALID, INVALID])

    def test_bad_draw(self):
        for draw in ([], [1] * 6, [1, 2, 3, 4, 5, 61], DRAW + [7], [0] + DRAW[:-1]):
            for rows in ([], [DRAW]):
                with self.assertRaises(ValueError):
                    score_many(draw, rows)

    @patch("brdocs.mega.subprocess.run")
    def test_partial_response(self, run):
        run.return_value.stdout = b"6 0 0 1\n"
        with self.assertRaises(RuntimeError):
            score_many(DRAW, [DRAW, DRAW])


if __name__ == "__main__":
    unittest.main()
