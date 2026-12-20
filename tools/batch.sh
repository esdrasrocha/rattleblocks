#!/usr/bin/env bash
# Keep only the count and verdicts on disk. Never publish a partial input batch.
set -euo pipefail
export LC_ALL=C
umask 077
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
# fd 3 connects tee to brcheck. The second copy goes to the row counter.
# The pipeline waits for both branches, including the final unterminated row.
if ! { tee /dev/fd/3 | awk 'END {print NR+0}' > "$tmp/count"; } 3>&1 |
    "$1" "$2" > "$tmp/verdicts"; then
  echo "Batch rejected. Check UTF-8 input and the native process. No verdicts published." >&2
  exit 2
fi
if ! awk -v expected="$(<"$tmp/count")" '
    $0 != "VALID" && $0 != "INVALID" {bad=1}
    END {exit (bad || NR != expected)}
  ' "$tmp/verdicts"; then
  echo "Batch rejected. Expected one VALID or INVALID per input row." >&2
  exit 2
fi
cat "$tmp/verdicts"
