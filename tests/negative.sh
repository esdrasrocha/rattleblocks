# Sourced by ./lab negative after a successful, unmodified baseline build.
# Keep the real crates untouched even if either experiment is interrupted.
work=$(mktemp -d brdocs_negative_XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
cp -R "$root/digits" "$root/cli" "$root/documents" "$work/"
sed -i 's/first + sum - 8 \* e/first + sum - 7 * e/' "$work/digits/src/lib.rt"
sed -i 's/register_person(\&restored)/register_person(exported.as_str())/' "$work/cli/src/main.rt"

reject() {
    local target=$1 pattern=$2 label=$3
    local log="$root/out/$label.log"
    if build "//$work/$target" >"$log" 2>&1; then
        echo "Unexpected success: $label" >&2
        exit 1
    fi
    if ! grep -Eq "$pattern" "$log"; then
        echo "Unexpected diagnostic for $label" >&2
        tail -40 "$log" >&2
        exit 1
    fi
    echo "Rejected as expected: $label"
}

reject digits:brdigits 'cnpj-returns-clause-formula-goal' wrong-weight
reject cli:brcheck 'error: expected `&Cpf`, found `&str`' raw-text

# Each mutation starts from the original parser. A generic build failure
# cannot pass these checks. Look for the named obligation from each proof.
mutate_document() {
    local edit=$1 pattern=$2 label=$3
    local src="$root/documents/src/lib.rt" dst="$work/documents/src/lib.rt"
    sed "$edit" "$src" >"$dst"
    if cmp -s "$src" "$dst"; then
        echo "Mutation did not change the source: $label" >&2
        exit 1
    fi
    reject documents:documents "$pattern" "$label"
}

mutate_document 's/if pair != 10 \* v\[9\]/if pair == 10 * v[9]/' \
    'Cpf-from_values-returns-then-pair-v-clause-decision-goal' inverted-cpf
mutate_document 's/if pair != 10 \* v\[12\]/if pair == 10 * v[12]/' \
    'Cnpj-from_values-returns-then-pair-v-clause-decision-goal' inverted-cnpj
mutate_document 's/c - 32 -/c - 31 -/' \
    'error: `value` has goals' wrong-case-fold
mutate_document 's/ || repeated_cpf(\&v)//' \
    'goal invariant_of-result, .*Cpf-invariant-Cpf' missing-repetition-check

# Rule boundaries and multiple lower tiers on one ticket.
