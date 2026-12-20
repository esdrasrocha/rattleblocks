"""Check the generator interface without a compiler. The real proof run uses --verify."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/rattle-contracts/scripts/generate.py"
RULES = ROOT / "examples/contracts"


class ContractTest(unittest.TestCase):
    def run_generator(self, source, target):
        return subprocess.run([sys.executable, SCRIPT, source, "--out", target],
                              capture_output=True, text=True)

    def test_examples_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("payment_days", "parcel_code"):
                target = Path(folder) / name
                rule = RULES / (name + ".json")
                result = self.run_generator(rule, target)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("Proof status pending", result.stdout)
                for item in ("BUILD.bazel", "src/lib.rt", "specs/Lib.antt", "proofs/Lib.antt"):
                    self.assertTrue((target / item).stat().st_size)
                self.assertNotEqual(self.run_generator(rule, target).returncode, 0)

    def test_invalid_input(self):
        with tempfile.TemporaryDirectory() as folder:
            source, target = Path(folder) / "case.json", Path(folder) / "crate"
            rule = json.loads((RULES / "payment_days.json").read_text())
            for change in ({"max": -1}, {"min": True}, {"reject": [30]}, {"extra": 1},
                           {"name": "../out"}, {"kind": "free_text"}):
                source.write_text(json.dumps({**rule, **change}))
                self.assertNotEqual(self.run_generator(source, target).returncode, 0)
                self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
