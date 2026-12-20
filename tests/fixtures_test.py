"""Regression tests for the public fixture format and replay failures."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from fixtures import RULES, generate, replay


class Fixtures(unittest.TestCase):
    def test_repeatable(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            a, b = Path(tmp) / "first", Path(tmp) / "second"
            generate(a, RULES, 105, 1)
            generate(b, ["cpf"], 105, 1)
            self.assertEqual((a / "cpf.jsonl").read_bytes(), (b / "cpf.jsonl").read_bytes())
            replay(a)
            with self.assertRaises(FileExistsError):
                generate(a, RULES, 1, 1)

    def test_tamper(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            path = Path(tmp) / "sample"
            generate(path, ["cpf"], 3, 42)
            rows = path / "cpf.jsonl"
            original = rows.read_bytes()
            for edited in (original.splitlines(keepends=True)[0], original.replace(b"true", b"false"),
                           original.replace(b'"row":0', b'"row":1'), original.replace(b'":', b'": ')):
                rows.write_bytes(edited)
                with self.assertRaises(ValueError):
                    replay(path)


if __name__ == "__main__":
    unittest.main()
