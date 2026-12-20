"""Run from the project root after installing the wheel or setting PYTHONPATH."""
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from brdocs import validate_many
from check import cases

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks"))
from reference import python_check


class AdapterTest(unittest.TestCase):
    def test_both_implementations_match_fixtures(self):
        for kind in ("cpf", "cnpj"):
            values, expected = zip(*cases(kind))
            self.assertEqual(validate_many(kind, iter(values), batch_size=257), list(expected))
            self.assertEqual([python_check(kind, v) for v in values], list(expected))

    def test_keep_alignment(self):
        valid = "10000098744"
        rows = [None, "", valid, valid + "\n" + valid, "🚲", None, valid + "\r", valid]
        self.assertEqual(validate_many("cpf", rows, batch_size=3),
                         [None, False, True, False, False, None, False, True])
        self.assertEqual(validate_many("cpf", []), [])

    def test_cnpj_record_boundaries(self):
        # CR/LF delimit records on the wire. Never trim them to reuse an approval.
        for value in ("11222333000181", "11.222.333/0001-81", "12.ABC.345/01DE-35"):
            rows = [value, value + "\n", "\r" + value, "\r\n" + value + "\n", " " + value + "\t", None]
            self.assertEqual(validate_many("cnpj", rows, batch_size=2),
                             [True, False, False, False, True, None])

    def test_bad_input(self):
        for value in (123, False, 1.5, b"01234567890"):
            with self.assertRaises(TypeError):
                validate_many("cpf", [value])
        with self.assertRaises(TypeError):
            validate_many("cnpj", "11222333000181")
        with self.assertRaises(ValueError):
            validate_many("nonsense", [])
        with self.assertRaises(ValueError):
            validate_many("cpf", [], batch_size=0)
        with self.assertRaises(FileNotFoundError):
            validate_many("cpf", ["a"], binary="out/no-such-checker")

    @patch("brdocs.subprocess.run")
    def test_protocol_failure_aborts(self, run):
        for data in [b"", b"VALID", b"INVALID\nVALID\n", b"BAD\n"]:
            run.return_value.stdout = data
            with self.assertRaises(RuntimeError):
                validate_many("cpf", ["10000098744"])
        run.side_effect = subprocess.CalledProcessError(2, "brcheck")
        with self.assertRaises(subprocess.CalledProcessError):
            validate_many("cpf", ["10000098744"])


if __name__ == "__main__":
    unittest.main()
