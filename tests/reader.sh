#!/usr/bin/env bash
# Run from the repository root to test the committed tree.
set -euo pipefail
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
git archive --format=zip --prefix=rattleblocks/ -o "$work/source.zip" HEAD
python3 -m zipfile -e "$work/source.zip" "$work/reader test"
cd "$work/reader test/rattleblocks"
bash lab doctor
test ! -e out
bash lab run
python3 tests/cli.py
python3 tests/check.py out/brcheck
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-demo.txt
python -m rattleblocks doctor
python tests/guides.py
python tools/reproduce.py --rows 2500
