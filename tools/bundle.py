"""Package a clean release checkout and a pinned wheel for offline Python use."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python tools/bundle.py path/to/release.whl")
    version = json.loads((ROOT / "python/brdocs/catalog.json").read_bytes())["package"]
    wheel = Path(sys.argv[1]).resolve(strict=True)
    digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
    url = (ROOT / "requirements-demo.txt").read_text().strip()
    if not url.endswith(f"/v{version}/{wheel.name}#sha256={digest}"):
        raise SystemExit("The wheel does not match the pinned demo requirement")
    if subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT):
        raise SystemExit("Commit or discard tracked changes before packaging")
    prefix = f"rattleblocks-{version}"
    target = wheel.parent / f"{prefix}-demo.zip"
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    with ZipFile(target, "x", compression=ZIP_DEFLATED) as archive:
        for name in filter(None, tracked):
            path = ROOT / name
            if path.is_symlink():
                raise ValueError("Unexpected symlink")
            archive.write(path, f"{prefix}/{name}")
        archive.write(wheel, f"{prefix}/{wheel.name}")
        archive.writestr(f"{prefix}/requirements-offline.txt",
                         f"--no-index\n./{wheel.name} --hash=sha256:{digest}\n")
    print(target.name, hashlib.sha256(target.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
