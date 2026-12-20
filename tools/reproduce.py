"""Exercise a release without the Rattle compiler. No downloads or permanent datasets."""
import argparse
import hashlib
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    print("+ python", *args, flush=True)
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spark", action="store_true", help="Also run the optional Spark tests")
    parser.add_argument("--rows", type=int, default=105, help="Synthetic rows per rule")
    args = parser.parse_args()
    if args.rows < 1 or not __debug__:
        parser.error("Use a positive row count and Python without -O")
    if sys.platform != "linux" or platform.machine() != "x86_64":
        parser.error("The current release requires Linux x86-64. Try tools/fixtures.py generate instead.")
    if "avx2" not in Path("/proc/cpuinfo").read_text().split():
        parser.error("AVX2 not detected on this host")
    try:
        from brdocs import _bundled, catalog, __version__
    except ModuleNotFoundError:
        parser.error("Install the matching wheel first. See the README.")
    import json
    manifest = json.loads((ROOT / "python/brdocs/catalog.json").read_bytes())
    if __version__ != manifest["package"] or catalog() != manifest:
        parser.error("The installed package and checkout differ. Pin the matching release tag.")
    for key, rule in manifest["rules"].items():
        artifact = _bundled(rule["executable"], rule["sha256"])
        if hashlib.sha256(artifact.read_bytes()).hexdigest() != rule["sha256"]:
            raise RuntimeError(f"Unexpected local artifact for {key}")
    run("-m", "rattleblocks", "doctor")
    run("tools/sync_market.py", "--check")
    run("examples/cases.py")
    run("examples/pipeline.py")
    run("examples/join.py")
    run("tools/join_demo.py", "--check")
    for suite in ("public_api", "pipeline_test", "compatibility", "python_adapter", "quality", "finance", "mega_adapter", "guards", "fixtures_test", "contracts"):
        run(f"tests/{suite}.py")
    with tempfile.TemporaryDirectory() as work:
        path = str(Path(work) / "sample")
        run("tools/fixtures.py", "generate", path, "--rows", str(args.rows))
        run("tools/fixtures.py", "replay", path)
    if args.spark:
        run("tests/spark_local.py")
        run("examples/reuse_pyspark.py")
    print(f"PASS v{__version__} · {len(manifest['rules'])} rules · {args.rows} rows per rule")


if __name__ == "__main__":
    main()
