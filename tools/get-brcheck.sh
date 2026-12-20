#!/usr/bin/env bash
# Extract just the native Rattle document CLI from the pinned release archive.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ $(uname -sm) != 'Linux x86_64' ]] || ! grep -qw avx2 /proc/cpuinfo; then
    echo "brcheck requires Linux x86-64 with AVX2." >&2
    exit 1
fi

dest=out/brcheck
digest=d04a9d9ef5db64657ce617cce4b2264b2456d7212afda88cd09c4fd4fac491d8
if [[ -e $dest || -L $dest ]]; then
    if [[ -x $dest ]] && printf '%s  %s\n' "$digest" "$dest" | sha256sum --check --quiet; then
        exit 0
    fi
    echo "Existing $dest differs from the release or is not executable. Leaving it untouched." >&2
    exit 1
fi

mkdir -p out
tmp=$(mktemp -d out/document-cli.XXXXXXXX)
trap 'rm -rf -- "$tmp"' EXIT
IFS='#' read -r url pin < requirements-demo.txt
[[ $url == https://github.com/esdrasrocha/rattleblocks/releases/download/* && $pin =~ ^sha256=[a-f0-9]{64}$ ]]
curl -fsSL --retry 2 "$url" -o "$tmp/release.whl"
printf '%s  %s\n' "${pin#sha256=}" "$tmp/release.whl" | sha256sum --check --quiet
unzip -p "$tmp/release.whl" brdocs/native/brcheck > "$tmp/brcheck"
printf '%s  %s\n' "$digest" "$tmp/brcheck" | sha256sum --check --quiet
chmod 755 "$tmp/brcheck"
ln "$tmp/brcheck" "$dest"
echo "Verified the release archive and installed $dest" >&2
