# Verify CPF and CNPJ with Rattle

[CPF and CNPJ](../README.md) · [Guides](README.md) · [Catalog](catalog.md)

Run `./lab run` from [main](../README.md#run-it-from-a-clone) to try the released binary. To test that binary with Python 3.10+, run `python3 tests/check.py out/brcheck`. Neither step uses the compiler. To check the project’s own proofs, follow the steps below.

## Why A and L share the same check digits

Try `12.ABC.345/01DE-35` and `12.LBC.345/01DE-35`. Ignore punctuation. The third character has weight 3 in the first sum and 4 in the second. Subtract 48 from the uppercase ASCII code. A gives 17 and L gives 28.

| Third character | First sum | Remainder | First digit | Second sum including first digit | Remainder | Second digit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 459 | 8 | 3 | 424 | 6 | 5 |
| L | 492 | 8 | 3 | 468 | 6 | 5 |
| B | 462 | 0 | 0 | 422 | 4 | 7 |

Each digit is zero for remainder 0 or 1. Otherwise subtract the remainder from 11. Replacing A with L adds 11 × 3 and 11 × 4. Both changes vanish modulo 11. B changes the first digit, which also affects the second sum. Try all four cases with the native program.

```bash
printf '%s\n' 12ABC34501DE35 12LBC34501DE35 12BBC34501DE35 12BBC34501DE07 | ./lab cnpj
# VALID
# VALID
# INVALID
# VALID
```

The proof checks agreement with the [formula](../rattle/digits/specs/Lib.antt). The formula permits shared endings. Never match customers or reuse a decision based on those two digits. Preserve the full input and verify the policy and artifact version before reuse.

```mermaid
flowchart TD
  S[Formula and contracts] --> V{Rattle checks}
  I[Implementation and proofs] --> V
  V -->|Fail| F[Review the diagnostic]
  V -->|Pass| E[Native executable]
  E --> B[Batch validation]
  D[New input rows] --> B
  B --> R[One verdict per row]
```

## Rebuild and check the proofs

Use Bash on x86-64 Linux with AVX2. Plan for 16 GiB of memory, about 20 GB of free space and a network connection for setup and the initial build. On Debian or Ubuntu, install the prerequisites with `sudo apt install build-essential git ca-certificates curl python3 zstd`.

The quick path trusts a **third-party compiler and precomputed upstream proof results** from [rattleup](https://github.com/mikamika06/rattleup/releases/tag/rattle-3237c1496). Review [setup-community](../setup-community) before opting in. The archive alone is about 882 MiB. The script pins the source revision and checks SHA-256 hashes. These identify the expected files and do not authenticate their publisher. For an alternative, see [building the compiler from source](#build-from-source). Run the following from the root of main.

```bash
./setup-community --trust-community-build
source ./out-env.sh
./lab documents
```

The command builds the document rules, prints the six examples from the README and runs the [independent reference](../tests/check.py). A successful run includes these lines.

```text
CPF: 4389 cases passed
CNPJ: 4641 cases passed
Streaming, typed composition and usage checks passed
Rejected as expected: wrong-weight
Rejected as expected: raw-text
Rejected as expected: inverted-cpf
Rejected as expected: inverted-cnpj
Rejected as expected: wrong-case-fold
Rejected as expected: missing-repetition-check
```

Each rejection must match a specific diagnostic. [Inspect the six edits](#break-it-on-purpose) and their logs. The original files are unchanged. Run `./out/brcheck demo` for the typed example or `./lab help` for other commands.

### Setup notes

- **ZIP extraction.** Use the [main ZIP](https://github.com/esdrasrocha/rattleblocks/archive/refs/heads/main.zip). If the extractor drops file modes, review the scripts and run `chmod +x setup-community lab`. The tagged v0.8.0 ZIP predates these focused commands.
- **Repeat runs.** Install once. Run `source ./out-env.sh` in each new shell before `./lab documents`. Each checkout needs its own tools directory. The default is the sibling `rattle-br-tools`. Set `BRDOCS_TOOLS` to an empty directory to override it.
- **Disk space.** Bazel also stores files under your home directory. Check that filesystem if a build runs out of space.
- **Package paths.** The [lab script](../lab) links each package from [rattle/](../rattle/) or [rattle/extra/](../rattle/extra/) into the generated `out/brdocs/` directory. The upstream workspace links `brdocs` to that directory to preserve the Bazel paths embedded in the published binaries. These local links are generated after extraction.

## Check a file or a single value

```bash
printf '%s\n' '100.000.987-44' '10000098745' | ./lab cpf
# VALID
# INVALID

printf '%s\n' '12.ABC.345/01DE-35' '12abc34501de36' | ./lab cnpj
# VALID
# INVALID
```

Use `./lab cpf < examples/cpf.txt` with one identifier per UTF-8 line. Keep IDs as text to preserve leading zeros. A blank line yields `INVALID`. A final newline is optional.

The [batch wrapper](../tools/batch.sh) stores only the row count and verdicts in a private temporary directory. Allow space for up to eight bytes per row plus filesystem overhead. It checks process status, count and labels before writing results in order. Invalid UTF-8 or a failed native process returns 2 with no verdicts on stdout. A release download or integrity failure can return another nonzero status. The raw `./out/brcheck` streams immediately and can leave partial output on failure. Always check exit status before replacing a result file.

```bash
tmp=$(mktemp ./results.XXXXXXXX) || exit 1
if ./lab cnpj < examples/cnpj.txt > "$tmp"; then
  mv -- "$tmp" results.txt
else
  rm -f -- "$tmp"
  exit 1
fi
```

After `./lab run`, use `python3 tests/cli.py` to replay the batch and failure cases.

| Mode | Compact input | Formatted input | Rules |
| --- | --- | --- | --- |
| `cpf` | `10000098744` | `100.000.987-44` | Nine ASCII digits and two check digits |
| `cnpj` | `11222333000181` | `11.222.333/0001-81` | Twelve ASCII digits and two check digits |
| `cnpj` | `12abc34501de35` | `12.ABC.345/01DE-35` | Twelve ASCII letters or digits and two numeric check digits |

The parser trims outer spaces, tabs, form feeds, carriage returns and line feeds, which is Rust's `trim_ascii` set. A vertical tab or a non-breaking space is not trimmed, unlike Python's `str.strip()`. The Python adapter rejects any CR or LF inside a supplied record before calling the native binary. The CLI uses line breaks to delimit records. The parser also uppercases ASCII letters and rejects repeated single-character IDs, misplaced punctuation and partially applied masks. Letters are valued by their uppercase ASCII code minus 48, so A is 17 and Z is 42. These are local parsing rules. Additional issuance restrictions are outside the experiment.

## How the pieces fit

The [demo](../rattle/cli/src/main.rt) uses the [documents library](../rattle/documents/src/lib.rt) like this.

```rust
let person = Cpf::parse("10000098744").unwrap();
let exported = person.formatted();
register_person(&person);
let restored = Cpf::parse(exported.as_str()).unwrap();
register_person(&restored);
```

The example uses fixed inputs. Handle `None` for untrusted text. The fields of `Cpf` and `Cnpj` are private. A consumer that takes `&Cpf` can reuse the same value without recalculating the digits. Formatting produces a separate string. If only the string crosses a file or service boundary, the receiver must parse it again. The two registration functions are demonstrations with no database writes.

To use the types in another Rattle target in the same workspace, add `"//brdocs/documents"` and `"//library/std"` to its Bazel dependencies and import `use documents::{Cnpj, Cpf};`. The lab script creates the `brdocs` symlink in the upstream Rattle workspace on first use.

## What Rattle checks

The [specification](../rattle/documents/specs/Lib.antt) describes the accepted text. The [Rattle library](../rattle/documents/src/lib.rt) declares the contracts, and the [AnTT proofs](../rattle/documents/proofs/Lib.antt) supply the arguments the automatic tactic needs. The library is marked `#![total]`. The checks apply to all inputs in the contracts, subject to the [toolchain assumptions](#build-from-source).

| Component | Guarantee |
| --- | --- |
| [Arithmetic](../rattle/digits/src/lib.rt) | Each result agrees with the [explicit weight rows](../rattle/digits/specs/Lib.antt) and is below 100. The integer 3 represents the digit pair 03. |
| Text and masks | `parse` relates the original string to the clean input using the standard library's ASCII trimming relation. The clean parser checks the exact length and punctuation and normalizes the characters. |
| Decision | `from_values` returns the input values wrapped in `Some` exactly when they meet the character, repetition and checksum rules. Every other input yields `None`. |
| Reuse | Each type has a proof-only `valid` field. Construction requires a proof. The read-only `values()` method exposes the same numerical values with a validity guarantee, without recomputing the checksum. |
| Formatting | `formatted()` produces the canonical mask. Applying the specified clean parser to the result recovers the original values, including any leading zeros. |
| Verdict | `cpf_verdict` and `cnpj_verdict` return the exact ASCII bytes for `VALID` on success and `INVALID` on failure. |

For example, this contract rules out both accepting an invalid CPF and rejecting a valid one, relative to the written specification.

```rust
fn from_values(v: [u8; 11]) -> Option<Cpf>
    ensures decision { result ≡ specs.acceptCpf v }
```

The [CLI](../rattle/cli/src/main.rt) uses Rattle's Rust dialect. Tests cover argument dispatch, UTF-8 line handling, printing and the demo. The functional proofs end at the library's returned value. The Python adapters, Spark execution and C baseline are outside these proofs. The native executable runs without Python.

## How the checksum works

For `100000987`, the CPF weighted sums are 84 and 117. Both leave remainder 7 modulo 11, so both check digits are 4. For each sum the digit is zero when the remainder is 0 or 1, and 11 minus the remainder otherwise.

The specification lists both weight rows explicitly. The implementation computes the first weighted sum once. For CPF, adding the sum of the base digits increases every weight by one. For CNPJ, the fifth weight wraps from 9 to 2, so the code also subtracts eight times the fifth value. Both calculations then add twice the first check digit to obtain the second weighted sum. Rattle checks the shortcut against the explicit rows. A mistake shared by the specification and implementation could still pass.

## Break it on purpose

Try the two endings for the same CNPJ base with the working program.

```bash
printf '%s\n' '00083000000011' '00083000000019' | ./lab cnpj
# VALID
# INVALID
```

With the wrong weight, the verdicts would flip. The compiler rejects the modified calculation before it can run. Look for `cnpj-returns-clause-formula-goal` in `out/wrong-weight.log`.

Both `./lab documents` and `./lab negative` build a good baseline, then change temporary copies of the source. The first six checks below include five proof failures and a type mismatch. Each experiment must fail with a specific diagnostic. See [the mutation script](../tests/negative.sh) and the matching logs under `out/`.

| Change | What catches it | Log |
| --- | --- | --- |
| Replace `8 * e` with `7 * e` in the CNPJ shortcut. | The explicit weight formula. Base `000830000000` would give 19 instead of 11. | `wrong-weight.log` |
| Pass exported text directly to `register_person`. | The type checker expects `&Cpf` and receives `&str`. | `raw-text.log` |
| Reverse the CPF check-digit comparison. | The CPF decision contract. | `inverted-cpf.log` |
| Reverse the CNPJ check-digit comparison. | The CNPJ decision contract. | `inverted-cnpj.log` |
| Subtract 31 instead of 32 when uppercasing ASCII letters. | The byte normalization contract. | `wrong-case-fold.log` |
| Skip the repeated-CPF check. | The type invariant rules out a value such as eleven zeros, even though the checksum matches. | `missing-repetition-check.log` |

Both `./lab documents` and `./lab test` check **4,389 CPF rows and 4,641 CNPJ rows**. The reference suite tries all 100 possible suffixes for each of five fixed bases, malformed masks, invalid character boundaries, letters in the check-digit positions, leading zeros and 1,000 seeded examples per type with both masked and compact forms and two altered suffixes. The [reference calculation](../tests/check.py) walks right to left and uses `(10 * total % 11) % 10`. Proof checking happens at build time. A running program only evaluates the validation logic for the current input.

## Full catalog checks

Use `./lab test` to build and test all five programs. Run `./lab negative` for the six document mistakes and [14 additional changes](../tests/negative.sh#L54). These include ignoring a difference of one cent and counting two customer matches as one. Every change must fail with its expected diagnostic.

See [the Python and Spark checks](reproduce.md) for the packaged release and [the contribution guide](../CONTRIBUTING.md) for local builds. The artifact integrity test compares each executable with its published digest. Review independently built executables if they differ.

## Build from source

This project pins [Rattle at 3237c1496](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56) and Bazel 9.3.1. To build your own compiler, follow the [upstream bootstrap instructions](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md#building-from-source) at that revision. Upstream estimates 4–6 hours on 12 cores with 32 GiB of RAM for the compiler bootstrap. This is a separate step from checking this project or running a batch. From this project, run the following with your own absolute workspace path.

```bash
export RATTLE_WORKSPACE=/path/to/anthropics/rattle/rattle
export BAZEL=bazel
export RATTLE_CHECKED=off
./lab documents
```

The reported run used the community toolchain with `checked=take` for upstream logic and libraries. The build checked this project's own crates locally. The full upstream verification exceeded the available memory here. The source-only route remains untested in this environment. See the [upstream threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md) for what the proof system trusts.

## Formula references

- [Brazilian National Treasury, GRU collection protocol, pp. 8–9](https://cdn.tesouro.gov.br/sistemas-internos/apex/producao/sistemas/thot/arquivos/publicacoes/31906_1049829/Protocolo_arrecadacao_GRU.pdf?v=3983#page=8) covers CPF and numeric CNPJ.
- [Receita Federal, alphanumeric CNPJ check-digit manual](https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/documentos-tecnicos/cnpj/manual-dv-cnpj.pdf) works through the example ending in 35.
