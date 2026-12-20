"""Inspect the installed catalog and run a local smoke test without a checkout."""
import argparse
import platform
from pathlib import Path
import sys
import subprocess

from . import __version__, catalog, left_join_rows, validate_many
from brdocs import _bundled, _snapshot


def doctor():
    if sys.platform != "linux" or platform.machine() != "x86_64":
        raise RuntimeError("Native checks require Linux x86-64")
    if "avx2" not in Path("/proc/cpuinfo").read_text().split():
        raise RuntimeError("AVX2 was not detected")
    artifacts = {(item["executable"], item["sha256"]) for item in catalog()["rules"].values()}
    for name, digest in sorted(artifacts):
        path = _bundled(name, digest)
        if not path.stat().st_mode & 0o111:
            raise RuntimeError(f"Missing execute permission for {name}")
    _snapshot()
    if validate_many("cpf", ["10000098744", "10000098745", None]) != [True, False, None]:
        raise RuntimeError("CPF smoke test failed")
    if left_join_rows([(2, 2), (1, 0)]) != [4, 1]:
        raise RuntimeError("Left join smoke test failed")
    print(f"OK · {len(artifacts)} native files · IBGE snapshot · CPF and left join examples")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["list", "doctor"], nargs="?", default="list")
    args = parser.parse_args()
    print(f"RattleBlocks v{__version__} · experimental")
    if args.command == "list":
        for key, rule in catalog()["rules"].items():
            runtime = "Python + PySpark" if rule["spark"] else "Python"
            print(f"{key:16} {rule['region']:7} {runtime:17} {rule['policy']}")
    else:
        try:
            doctor()
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            parser.exit(1, f"Check failed: {error}\n")


if __name__ == "__main__":
    main()
