"""Build the self-contained Linux wheel from a tested, pinned brcheck artifact."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from wheel.wheelfile import WheelFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from brdocs import RELEASE_SHA256, __version__


def main():
    checker = ROOT / "out/brcheck"
    if sha256(checker.read_bytes()).hexdigest() != RELEASE_SHA256:
        raise SystemExit("Review the native executable before updating the pinned hash")
    manifest = json.loads((ROOT / "python/brdocs/catalog.json").read_bytes())
    if manifest["package"] != __version__:
        raise SystemExit("Wrong release manifest version")
    artifacts = {}
    for rule in manifest["rules"].values():
        path = ROOT / "out" / rule["executable"]
        if sha256(path.read_bytes()).hexdigest() != rule["sha256"]:
            raise SystemExit(f"Unreviewed executable for {rule['policy']}")
        artifacts[path.name] = path
    upstream = Path(sys.argv[1]).resolve()
    rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=upstream, text=True).strip()
    if rev != manifest["rattle_commit"] or rev != "3237c1496bb7566637d2bacf51c67d8c984d4e56":
        raise SystemExit("Wrong Rattle checkout")
    tag = "py3-none-linux_x86_64"
    output = ROOT / f"dist/rattle_br_docs-{__version__}-{tag}.whl"
    output.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        subprocess.run([sys.executable, "-m", "pip", "wheel", ".", "-w", work,
                        "--no-build-isolation", "--no-deps"], cwd=ROOT, check=True)
        with ZipFile(next(Path(work).glob("*.whl"))) as src, WheelFile(str(output), "w") as dest:
            for name in src.namelist():
                if name.endswith(".dist-info/RECORD"):
                    continue
                data = src.read(name)
                if name.endswith(".dist-info/WHEEL"):
                    data = data.replace(b"Root-Is-Purelib: true", b"Root-Is-Purelib: false")
                    data = data.replace(b"py3-none-any", tag.encode())
                dest.writestr(name, data)
            for name, path in artifacts.items():
                dest.write(str(path), "brdocs/native/" + name)
            notices = [upstream / base / fn for base in ("", "rattle")
                       for fn in ("NOTICE", "LICENSE")]
            for path in (upstream / "rattle/library").rglob("*"):
                if ("third_party" in path.parts and path.is_file()
                        and path.name.upper().startswith(("COPYRIGHT", "COPYING", "LICENSE",
                                                         "NOTICE", "UNLICENSE", "AUTHORS"))
                        and path.suffix not in (".rt", ".antt")):
                    notices.append(path)
            for path in sorted(notices):
                dest.write(str(path), "brdocs/notices/" + str(path.relative_to(upstream)))
    print(output.name, sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
