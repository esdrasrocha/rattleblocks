"""Run after bash lab run. Uses only Python's standard library."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


def invoke(*args, data=b"", status=0, **env):
    result = subprocess.run(["bash", *args], input=data, capture_output=True,
                            env={**os.environ, **env}, timeout=30)
    if result.returncode != status:
        raise AssertionError((args, result.returncode, result.stderr[:500]))
    return result.stdout


class ReaderTest(unittest.TestCase):
    def test_readme(self):
        expected = Path("README.md").read_bytes().split(b"```text\n")[1].split(b"```")[0]
        self.assertEqual(invoke("lab", "run"), expected)
        self.assertIn(b"Verified cached", invoke("lab", "doctor"))

    def test_usage(self):
        for args in [("run", "cpf"), ("cpf", "file"), ("build", "extra"), ("unknown",)]:
            self.assertEqual(invoke("lab", *args, status=2), b"")

    def test_batch(self):
        self.assertEqual(invoke("lab", "cpf"), b"")
        self.assertEqual(invoke("lab", "cpf", data=b"10000098744\r\n\n10000098745"),
                         b"VALID\nINVALID\nINVALID\n")
        records = b"12.ABC.345/01DE-35\n12.LBC.345/01DE-35\n12.BBC.345/01DE-35\n12.BBC.345/01DE-07\n"
        self.assertEqual(invoke("lab", "cnpj", data=records * 25000),
                         b"VALID\nVALID\nINVALID\nVALID\n" * 25000)

    def test_late_read_failure(self):
        data = b"10000098744\n" * 50000 + b"\xff\n"
        self.assertEqual(invoke("lab", "cpf", data=data, status=2), b"")

    def test_incomplete_or_unexpected_output(self):
        with tempfile.TemporaryDirectory() as directory:
            stub = Path(directory, "stub")
            stub.write_text('#!/bin/bash\ncat >/dev/null\nprintf "%s" "$REPLY_DATA"\nexit "$CODE"\n')
            stub.chmod(0o700)
            for output, code in [("", 0), ("VALID\nINVALID\n", 0), ("UNKNOWN\n", 0), ("VALID\n", 9)]:
                self.assertEqual(invoke("tools/batch.sh", stub, "cpf", data=b"x\n", status=2,
                                        TMPDIR=directory, REPLY_DATA=output, CODE=str(code)), b"")
                self.assertEqual(list(Path(directory).iterdir()), [stub])


if __name__ == "__main__":
    unittest.main()
