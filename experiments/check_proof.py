"""Check experiments/CnpjReuse.antt against the specification files of this checkout.

Needs only the AnTT checker, built from the pinned Rattle revision with
`cargo build --release -p antt` and available as `antt` on PATH. The Rattle
compiler is not required and nothing in the checkout is modified.

    python3 experiments/check_proof.py --antt-lib /path/to/rattle/antt/lib
"""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--antt-lib", type=Path, required=True, help="The antt/lib folder of the pinned Rattle checkout")
    args = parser.parse_args()
    lib = args.antt_lib.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="cnpj-reuse-") as work:
        folder = Path(work)
        src = folder / "src"
        src.mkdir()
        shutil.copy(ROOT / "digits/specs/Lib.antt", src / "Digits.antt")
        text = (ROOT / "documents/specs/Lib.antt").read_text(encoding="utf-8")
        text = text.replace("from Rattle.brdigits.specs use cpf, cnpj", "from specs.Digits use cpf, cnpj")
        text = text.replace("from Rattle.core.specs.Text.Str.Pattern use Trims\n", "")
        text = text.replace("from Rattle.core.specs.Text.Char use is_ascii_whitespace\n", "")
        # `Parsed` and `Verdict` tie the parser to Rattle's trimming relation. The parser itself stands alone.
        text, a = re.subn(r"\nabbrev pub Parsed :.*?\n\n", "\n", text, flags=re.S)
        text, b = re.subn(r"\nabbrev pub Verdict :.*?\Z", "\n", text, flags=re.S)
        if (a, b) != (1, 1) or "Rattle." in text:
            raise SystemExit("The specification layout changed. Update this script.")
        (src / "Documents.antt").write_text(text, encoding="utf-8")
        shutil.copy(Path(__file__).with_name("CnpjReuse.antt"), src / "CnpjReuse.antt")
        (src / "Lib.antt").write_text("pub mod Digits\npub mod Documents\npub mod CnpjReuse\n")
        (folder / "antt-project.json").write_text(json.dumps({
            "name": "specs", "mounts": {"std": str(lib), "native": str(lib / "native")},
            "native-extensions": ["nat"]}))
        run = subprocess.run(["antt", "check", "--no-cache", "src"], cwd=folder, capture_output=True, text=True)
        print((run.stdout + run.stderr).strip())
        if run.returncode:
            raise SystemExit("REJECTED")
        print("ACCEPTED · the certificate holds for the CNPJ specification in this checkout")


if __name__ == "__main__":
    main()
