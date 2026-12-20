#!/usr/bin/env bash
# Read-only checks. Never install tools or source an environment file here.
set -eu
cd "$(dirname "$0")/.."
status=0
check_commands() {
  local name missing=()
  for name in "$@"; do
    command -v "$name" >/dev/null || missing+=("$name")
  done
  if (( ${#missing[@]} )); then
    echo "Missing commands: ${missing[*]}"
    return 1
  fi
}

echo "Native examples and batches"
if [[ ! -d /dev/fd ]]; then
  echo 'Missing /dev/fd for batch processing'
  status=1
elif check_commands bash uname grep sha256sum paste cat tee awk mktemp rm dirname; then
  if bash tools/get-brcheck.sh --check; then
    echo "OK: ./lab run, ./lab cpf and ./lab cnpj"
  else
    status=1
  fi
else
  status=1
fi

echo "Optional Rattle compiler"
if ! check_commands git gcc g++ python3 zstd tar curl sed install realpath ln cp cmp; then
  echo "See docs/verification.md for build prerequisites."
elif [[ -z ${RATTLE_WORKSPACE:-} ]]; then
  if [[ -f out-env.sh ]]; then
    echo "Review and run source ./out-env.sh before ./lab documents."
  else
    echo "No workspace selected. See docs/verification.md for setup."
  fi
elif [[ ! -x $RATTLE_WORKSPACE/build/rattle ]] ||
     [[ $(git -C "$RATTLE_WORKSPACE" rev-parse HEAD 2>/dev/null) != "$1" ]] ||
     ! command -v "${BAZEL:-bazel}" >/dev/null; then
  echo "Check RATTLE_WORKSPACE, the pinned revision and BAZEL."
  status=1
else
  echo "OK: pinned workspace, compiler and Bazel found. Try ./lab documents."
fi
exit "$status"
