"""Repeat a clean, offline install from a reviewed demo ZIP. Uses Python 3.10+ on Linux."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import venv
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    version = json.loads((ROOT / "python/brdocs/catalog.json").read_text())["package"]
    checksums = ROOT / "benchmarks" / f"v{version}" / "SHA256SUMS"
    expected = {name: digest for digest, name in
                (line.split() for line in checksums.read_text().splitlines())}
    name = f"rattleblocks-{version}-demo.zip"
    archive = args.archive.read_bytes()
    digest = hashlib.sha256(archive).hexdigest()
    if digest != expected[name]:
        parser.error(f"Expected the reviewed {name}. Refusing to install a different archive.")
    from io import BytesIO
    with tempfile.TemporaryDirectory(prefix="RattleBlocks test ") as work:
        with ZipFile(BytesIO(archive)) as zip_file:
            zip_file.extractall(work)
        path = Path(work) / f"rattleblocks-{version}"
        env = dict(os.environ, PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1",
                   PIP_NO_CACHE_DIR="1", PYTHONNOUSERSITE="1")
        for key in ("PYTHONPATH", "PYTHONHOME", "PYTHONOPTIMIZE", "VIRTUAL_ENV"):
            env.pop(key, None)
        venv.create(path / ".venv", with_pip=True)
        python = path / ".venv/bin/python"
        checks = []
        commands = [
            ["-m", "pip", "install", "--no-index", "-r", "requirements-offline.txt"],
            ["-m", "pip", "check"],
            ["-m", "rattleblocks", "doctor"],
            ["-m", "rattleblocks", "list"],
            ["examples/cases.py"],
            ["examples/join.py"],
            ["examples/pipeline.py"],
            ["tools/reproduce.py"],
            ["tools/reproduce.py", "--rows", "2500"],
        ]
        for command in commands:
            run = subprocess.run([python, *command], cwd=path, env=env, capture_output=True,
                                 text=True, timeout=300)
            if run.returncode:
                raise SystemExit(f"Failed {command}\n{run.stdout}\n{run.stderr}")
            if command[0] == "tools/reproduce.py" and f"PASS v{version}" not in run.stdout:
                raise SystemExit("Missing final test summary")
            checks.append({"command": "python " + " ".join(command), "exit_code": run.returncode})
        print(json.dumps(dict(version=version, archive=name, sha256=digest, checks=checks), indent=2))


if __name__ == "__main__":
    main()
