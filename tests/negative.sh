# Sourced by ./lab documents or ./lab negative after a successful, unmodified baseline build.
# Keep the real crates untouched even if either experiment is interrupted.
work=$(mktemp -d brdocs_negative_XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
cp -R "$root/rattle/digits" "$root/rattle/cli" "$root/rattle/documents" "$work/"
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
    local src="$root/rattle/documents/src/lib.rt" dst="$work/documents/src/lib.rt"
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

# The document-only target stops after five proof failures and one type error.
if [[ ${1:-} == documents ]]; then
    return 0
fi

# Rule boundaries and multiple lower tiers on one ticket.
cp -R "$root/rattle/extra/mega" "$work/"
sed -i 's/return 15 \* choose_two/return 14 * choose_two/' "$work/mega/src/lib.rt"
reject mega:mega 'goal returns-then-h-eq6-clause-count, .*specs.quadra' wrong-quadra
sed 's/v\[19\] <= 60/v[19] <= 61/' "$root/rattle/extra/mega/src/lib.rt" > "$work/mega/src/lib.rt"
reject mega:mega 'goal invariant_of-result, .*Ticket-invariant-Ticket' wrong-ticket-limit

cp -R "$root/rattle/extra/quality" "$work/"
mutate_quality() {
    sed "$1" "$root/rattle/extra/quality/src/lib.rt" > "$work/quality/src/lib.rt"
    reject quality:quality "$2" "$3"
}
mutate_quality 's/let count = 2u64/let count = 1u64/' 'goal .*specs.totals' cnab-missing-header
mutate_quality 's/month <= 12/month <= 13/' 'goal .*specs.invoice' nfe-month
mutate_quality 's/code == candidate/code != candidate/' 'goal .*specs.city' ibge-lookup
mutate_quality 's/3 \* triples/2 * triples/' 'goal .*specs.gtin' gtin-weight
mutate_quality 's/v\[3\] == 9/v[3] == 6/' 'goal .*specs.isbn' isbn-prefix
mutate_quality 's/else { 32 }/else { 16 }/' 'goal .*specs.findings' bank-income

cp -R "$root/rattle/extra/finance" "$work/"
sed -i 's/amount % periods\]/0]/' "$work/finance/src/lib.rt"
reject finance:finance 'goal .*clause-conservation' lost-cents

cp -R "$root/rattle/extra/guard" "$work/"
sed -i 's/right < 2/right < 3/' "$work/guard/src/lib.rt"
reject guard:guard 'goal .*specs.outputRows' missed-duplicate
sed 's/status != 1/status == 2/' "$root/rattle/extra/guard/src/lib.rt" > "$work/guard/src/lib.rt"
reject guard:guard 'goal .*specs.permitted' unchecked-blocklist
sed 's/if right > 0 { 0 } else { left }/if right > 0 { 0 } else { 0 }/' "$root/rattle/extra/guard/src/lib.rt" > "$work/guard/src/lib.rt"
reject guard:guard 'goal .*specs.missingRows' silent-missing-reference
sed 's/if a == b { 0u8 } else { 2 }/if a == b { 0u8 } else { 0 }/' "$root/rattle/extra/guard/src/lib.rt" > "$work/guard/src/lib.rt"
reject guard:guard 'goal .*specs.discrepancies' ignore-cents
sed 's/(failed == 0)/(failed <= 1)/' "$root/rattle/extra/guard/src/lib.rt" > "$work/guard/src/lib.rt"
reject guard:guard 'goal .*specs.accepted' one-bad-partition
