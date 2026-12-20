"""Replay the README and Python guides offline with the installed release wheel."""
import argparse
from pathlib import Path
import re
from shutil import copy2
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def check_quickstart():
    """Run the actual shell entry point without network access or compiler setup."""
    from brdocs import _bundled

    expected = (ROOT / "README.md").read_text().split("```text\n", 1)[1].split("```", 1)[0]
    with TemporaryDirectory(prefix="reader checkout ") as folder:
        root = Path(folder)
        for name in ("lab", "tools/get-brcheck.sh", "examples/cpf.txt", "examples/cnpj.txt"):
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            copy2(ROOT / name, root / name)
        (root / "out").mkdir()
        binary = root / "out/brcheck"
        copy2(_bundled(), binary)
        command = ["bash", str(root / "lab"), "run"]
        result = subprocess.run(command, check=True, text=True, capture_output=True, timeout=15)
        assert result.stdout == expected, result.stdout
        binary.write_bytes(b"unrecognized local build")
        refused = subprocess.run(command, capture_output=True, timeout=15)
        assert refused.returncode != 0 and b"Leaving it untouched" in refused.stderr
        assert binary.read_bytes() == b"unrecognized local build"
    print("README output and local build protection passed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spark", action="store_true", help="Run the optional local Spark examples too")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Enable Python assertions to run the examples")
    sys.path.insert(0, str(Path.cwd()))
    check_quickstart()
    spark = None
    count = 0
    try:
        docs = ROOT / "docs"
        pages = [ROOT / "README.md", *sorted(docs.rglob("*.md"))]
        pages.remove(docs / "pyspark.md")
        if args.spark:
            pages.insert(0, docs / "pyspark.md")
        for page in pages:
            scope = {"__name__": "__main__", "spark": spark}
            text = page.read_text()
            for match in re.finditer(r"^```python\n(.*?)^```$", text, re.M | re.S):
                block = match.group(1)
                heading = text[:match.start()].rsplit("\n## ", 1)[-1].splitlines()[0]
                if not args.spark and ("PySpark" in heading or "rattleblocks.spark" in block):
                    continue
                print(f"Running {page.name} · {block.splitlines()[0]}", flush=True)
                exec(compile(block, str(page), "exec"), scope)
                count += 1
                if page.name == "pyspark.md":
                    spark = scope["spark"]
        print(f"Passed {count} Python examples")
    finally:
        if spark is not None:
            spark.stop()


if __name__ == "__main__":
    main()
