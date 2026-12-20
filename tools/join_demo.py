"""Build the ten real SQLite/Rattle observations displayed by the offline catalog page."""
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "examples"))
from join import experiment

target = root / "docs/join-demo.json"
result = json.dumps([experiment(i, b) for b in (False, True) for i in range(5)], indent=2) + "\n"
if "--check" in sys.argv:
    if target.read_text() != result:
        raise SystemExit("Refresh with python3 tools/join_demo.py")
else:
    target.write_text(result)
