"""Run the reviewed Python examples in order with the installed package, from the project root."""
import argparse
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spark", action="store_true", help="Run the optional local Spark examples too")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Enable Python assertions to run the examples")
    sys.path.insert(0, str(Path.cwd()))
    spark = None
    count = 0
    try:
        docs = ROOT / "docs"
        pages = [ROOT / "README.md", *sorted(docs.glob("*.md"))]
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
