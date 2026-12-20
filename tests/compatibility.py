"""Compare the current wheel with the published v0.6.0 fixture fingerprints."""
from pathlib import Path
import json
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from fixtures import generate, replay

baseline = json.loads(Path(__file__).with_name("baseline-v0.6.0.json").read_bytes())
with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp) / "compatibility"
    generate(folder, baseline["files"].keys(), baseline["rows_per_rule"], baseline["seed"])
    current = json.loads((folder / "manifest.json").read_bytes())
    for key, expected in baseline["files"].items():
        if current["files"][key] != expected:
            raise RuntimeError(f"Review changes to {key} policy or fixture bytes since v0.6.0")
    replay(folder)
    print("v0.6.0 policy IDs, fixture hashes and sampled outputs agree")
