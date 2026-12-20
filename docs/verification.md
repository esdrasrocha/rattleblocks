# Verify and build the rules

[Quick start](../README.md#run-it-from-a-clone) · [Test report](release-review.md) · [All rules](catalog.md)

To run CPF and CNPJ without a compiler, [extract the native CLI](../README.md#run-it-from-a-clone). To inspect how the proofs were checked, read the [build assumptions](#build-from-source). The following steps are for developers.

## Rebuild and check the proofs

Use Bash on x86-64 Linux with AVX2. Plan for 16 GiB of memory, about 20 GB of free space and a network connection for setup and the initial build. On Debian or Ubuntu, install the prerequisites with `sudo apt install build-essential git ca-certificates curl python3 zstd`.

The quick path trusts a **third-party compiler and precomputed upstream proof results** from [rattleup](https://github.com/mikamika06/rattleup/releases/tag/rattle-3237c1496). Review [setup-community](../setup-community) before opting in. The archive alone is about 882 MiB. The script pins the source revision and checks SHA-256 hashes. These identify the expected files and do not authenticate their publisher. A [source build](#build-from-source) is also available.

```bash
git clone https://github.com/esdrasrocha/rattleblocks.git
cd rattleblocks
./setup-community --trust-community-build
source ./out-env.sh
./lab documents
./out/brcheck demo
```

Run these commands on `main`. The `documents` target builds the CPF/CNPJ CLI and its dependencies, runs the independent test suite, then checks six intentionally broken builds. Use `./lab demo` for just the native example. For the full catalog, run `./lab test` and `./lab negative`. The v0.8.0 tag predates the focused target and three CNPJ tests.

If you extracted the source ZIP, start with the setup command in the extracted directory. Use a separate tool directory per checkout because each toolchain links to a single project path. When the extractor drops file modes, review the scripts and restore them with `chmod +x setup-community lab tests/negative.sh`.

Setup installs tools in a fresh sibling directory named `rattle-br-tools`. Set `BRDOCS_TOOLS` before setup to choose a different empty directory. In a fresh shell, run `source ./out-env.sh` again before using `./lab`. Use `./lab build` to compile without running the Python test suite.

For local development, run `export PYTHONPATH="$PWD/python"` from the repository root and `python3 tests/python_adapter.py`. The source adapter locates `out/brcheck`. For Spark, pass your reviewed executable path and digest explicitly when they differ from the bundled release.

The release builder [tools/linux_wheel.py](../tools/linux_wheel.py) takes the pinned upstream Git checkout root as its argument. Run it with Python, pip, setuptools 77+ and wheel installed. It checks the approved native digests, adds five executables and upstream notices, then writes a platform wheel under `dist/`. An ordinary `pip wheel .` builds only the Python wrapper.

## Check a file or a single value

```bash
printf '%s\n' '100.000.987-44' '10000098745' | ./out/brcheck cpf
# VALID
# INVALID

printf '%s\n' '12.ABC.345/01DE-35' '12abc34501de36' | ./out/brcheck cnpj
# VALID
# INVALID
```

For a batch, use `./out/brcheck cpf < examples.txt` with one identifier per UTF-8 line. Preserve leading zeros by keeping IDs as text. The CLI writes one verdict per line in input order without echoing the IDs. Invalid records are normal results. Exit code 0 means the stream was processed. Bad arguments or an input read error return 2.

| Mode | Compact input | Formatted input | Rules |
| --- | --- | --- | --- |
| `cpf` | `10000098744` | `100.000.987-44` | Nine ASCII digits and two check digits |
| `cnpj` | `11222333000181` | `11.222.333/0001-81` | Twelve ASCII digits and two check digits |
| `cnpj` | `12abc34501de35` | `12.ABC.345/01DE-35` | Twelve ASCII letters or digits and two numeric check digits |

The parser trims outer spaces, tabs, form feeds, carriage returns and line feeds, which is Rust's `trim_ascii` set. A vertical tab or a non-breaking space is not trimmed, unlike Python's `str.strip()`. The Python adapter rejects any CR or LF inside a supplied record before calling the native binary. The CLI uses line breaks to delimit records. The parser also uppercases ASCII letters and rejects repeated single-character IDs, misplaced punctuation and partially applied masks. Letters are valued by their uppercase ASCII code minus 48, so A is 17 and Z is 42. These are local parsing rules. Additional issuance restrictions are outside the experiment.

## How the pieces fit

The [demo](../cli/src/main.rt) uses the [documents library](../documents/src/lib.rt) like this.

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

The [pipeline proofs](pipeline.md#what-the-proofs-cover) cover the old and new join expressions, partition comparison and the final decision. The document proofs below cover CPF and CNPJ.

The [specification](../documents/specs/Lib.antt) describes the accepted text. The [Rattle library](../documents/src/lib.rt) declares the contracts, and the [AnTT proofs](../documents/proofs/Lib.antt) supply the arguments the automatic tactic needs. The library is marked `#![total]`. The checks apply to all inputs in the contracts, subject to the [toolchain assumptions](#build-from-source).

| Component | Guarantee |
| --- | --- |
| [Arithmetic](../digits/src/lib.rt) | Each result agrees with the [explicit weight rows](../digits/specs/Lib.antt) and is below 100. The integer 3 represents the digit pair 03. |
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

The [CLI](../cli/src/main.rt) uses Rattle's Rust dialect. Tests cover argument dispatch, UTF-8 line handling, printing and the demo. The functional proofs end at the library's returned value. The Python adapters, Spark execution and C baseline are outside these proofs. The native executable runs without Python.

## How the checksum works

For `100000987`, the CPF weighted sums are 84 and 117. Both leave remainder 7 modulo 11, so both check digits are 4. For each sum the digit is zero when the remainder is 0 or 1, and 11 minus the remainder otherwise.

The specification lists both weight rows explicitly. The implementation computes the first weighted sum once. For CPF, adding the sum of the base digits increases every weight by one. For CNPJ, the fifth weight wraps from 9 to 2, so the code also subtracts eight times the fifth value. Both calculations then add twice the first check digit to obtain the second weighted sum. Rattle checks the shortcut against the explicit rows. A mistake shared by the specification and implementation could still pass.

## Break it on purpose

Both `./lab documents` and `./lab negative` build a good baseline, then change temporary copies of the source. The first six checks below include five proof failures and a type mismatch. Each experiment must fail with a specific diagnostic. See [the mutation script](../tests/negative.sh) and the matching logs under `out/`.

| Change | What catches it | Log |
| --- | --- | --- |
| Replace `8 * e` with `7 * e` in the CNPJ shortcut. | The explicit weight formula. Base `000830000000` would give 19 instead of 11. | `wrong-weight.log` |
| Pass exported text directly to `register_person`. | The type checker expects `&Cpf` and receives `&str`. | `raw-text.log` |
| Reverse the CPF check-digit comparison. | The CPF decision contract. | `inverted-cpf.log` |
| Reverse the CNPJ check-digit comparison. | The CNPJ decision contract. | `inverted-cnpj.log` |
| Subtract 31 instead of 32 when uppercasing ASCII letters. | The byte normalization contract. | `wrong-case-fold.log` |
| Skip the repeated-CPF check. | The type invariant rules out a value such as eleven zeros, even though the checksum matches. | `missing-repetition-check.log` |

`./lab test` checks **4,389 CPF rows and 4,641 CNPJ rows**. It tries all 100 possible suffixes for each of five fixed bases, malformed masks, invalid character boundaries, letters in the check-digit positions, leading zeros and 1,000 seeded examples per type with both masked and compact forms and two altered suffixes. The [reference calculation](../tests/check.py) walks right to left and uses `(10 * total % 11) % 10`. Proof checking happens at build time. A running program only evaluates the validation logic for the current input.

### Fourteen more rejected changes

The original six document checks are joined by fourteen additional temporary mutations. The negative harness also rejects a wrong quadra multiplier, allowing 61 on a ticket, excluding the CNAB header, allowing a thirteenth month on an invoice, reversing IBGE equality, changing a GTIN weight, allowing a different ISBN prefix, colliding bank issue bits and discarding the allocation remainder. Three [guard](../guard/src/lib.rt) mutations skip a second matching row, accept an unavailable blocklist result or count missing references as zero. See `missed-duplicate.log`, `unchecked-blocklist.log` and `silent-missing-reference.log`. Two further mutations ignore a difference in cents or accept one failed partition. See `ignore-cents.log` and `one-bad-partition.log`. Each requires a named failure. These checks challenge the implementation while holding the specifications fixed.

To check the packaged release, install the [matching wheel](../README.md#start-from-a-zip) in a clean environment and run `python tools/reproduce.py`. This replays integration checks without rebuilding proofs.

To check local source after building with the pinned tools, use the following commands.

```bash
export PYTHONPATH="$PWD/python"
for test in python_adapter mega_adapter quality finance guards pipeline_test public_api compatibility fixtures_test contracts; do
  python3 "tests/$test.py" || exit 1
done
python3 examples/cases.py
python3 tools/sync_market.py --check
```

The artifact integrity test checks the published executable digests. Independently built artifacts may differ and must be reviewed separately. For Spark, follow the [PySpark guide](pyspark.md). For new components see the [proof scope for each rule](catalog.md).

## Build from source

This project pins [Rattle at 3237c1496](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56) and Bazel 9.3.1. To build your own compiler, follow the [upstream bootstrap instructions](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md#building-from-source) at that revision. Budget 32 GiB of RAM and several hours. From this project, run the following with your own absolute workspace path.

```bash
export RATTLE_WORKSPACE=/path/to/anthropics/rattle/rattle
export BAZEL=bazel
export RATTLE_CHECKED=off
./lab test
./lab negative
```

The reported run used the community toolchain with `checked=take` for upstream logic and libraries. The build checked this project's own crates locally. The full upstream verification exceeded the available memory here. The source-only route remains untested in this environment. See the [upstream threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md) for what the proof system trusts.

## Formula references

- [Brazilian National Treasury, GRU collection protocol, pp. 8–9](https://cdn.tesouro.gov.br/sistemas-internos/apex/producao/sistemas/thot/arquivos/publicacoes/31906_1049829/Protocolo_arrecadacao_GRU.pdf?v=3983#page=8) covers CPF and numeric CNPJ.
- [Receita Federal, alphanumeric CNPJ check-digit manual](https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/documentos-tecnicos/cnpj/manual-dv-cnpj.pdf) works through the example ending in 35.
