# CPF and CNPJ validation in Rattle

[**Try v0.3.0**](https://github.com/esdrasrocha/rattle-br-docs/releases/tag/v0.3.0) · [Databricks notebook](examples/databricks.py) · [Benchmarks](benchmarks/README.md) · [Proofs](documents/proofs/Lib.antt) · [MIT license](LICENSE)

What happens if one developer reverses a single comparison and starts accepting the wrong check digits? In this experiment, **the Rattle build fails**. Try the change yourself with `./lab negative`.

The library checks Brazilian CPF and numeric or alphanumeric CNPJ identifiers. Use the native command line, call it in batches from Python, or store validation results in a Spark pipeline. The [Rattle contracts](documents/src/lib.rt) connect each decision to a [mathematical specification in AnTT](documents/specs/Lib.antt).

## Why Brazil makes a good test case

- **CPF identifies individuals.** Eleven digits can look perfectly plausible and still fail either of two linked modulo-11 calculations. `100.000.987-44` passes. Change the last digit to 5 and it fails. Leading zeros matter. Eleven zeros satisfy the arithmetic but fail the repetition rule.
- **CNPJ identifies organizations.** Brazil introduced an [alphanumeric format](https://www.gov.br/receitafederal/pt-br/acesso-a-informacao/acoes-e-programas/programas-e-atividades/cnpj-alfanumerico) in July 2026 alongside existing numeric IDs. The first twelve positions can contain letters and numbers. The last two remain decimal digits. Casting the column to an integer or stripping every non-digit can destroy the original value. The official example `12.ABC.345/01DE-35` passes.

Ordinary functions in [Python](benchmarks/reference.py), [C](benchmarks/reference.c), Rust or other languages can implement these rules. This project uses [Rattle](https://github.com/anthropics/rattle) to investigate a different question. Can a verified constructor establish a property that later functions can reuse without rechecking the ID? The [formatting proof](documents/proofs/Lib.antt) is a working example.

**Scope.** `VALID` means the input matches the project's syntax and checksum rules. Issuance, ownership and registration status require other evidence. The validator runs offline. This is a research prototype. Start with synthetic data in an isolated environment.

## Try it without compiling

Use x86-64 Linux with AVX2. The [release](https://github.com/esdrasrocha/rattle-br-docs/releases/tag/v0.3.0) includes the native executable, Python wheel, examples, tests and notices. The build used a community compiler and precomputed upstream proofs. Review the [trust assumptions](#build-from-source) first. Checksums detect changes relative to the release manifest. They do not independently authenticate the publisher.

```bash
base=https://github.com/esdrasrocha/rattle-br-docs/releases/download/v0.3.0
curl -fLO "$base/brdocs-0.3.0-linux-x86_64.tar.gz"
curl -fLO "$base/SHA256SUMS"
sha256sum -c SHA256SUMS
tar -xzf brdocs-0.3.0-linux-x86_64.tar.gz
cd brdocs-0.3.0
./out/brcheck demo
printf '%s\n' '12.ABC.345/01DE-35' '12abc34501de36' | ./out/brcheck cnpj
# VALID
# INVALID
```

### From Python

Use Python 3.10+ in the extracted folder. The wheel provides the adapter and `out/brcheck` does the validation.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install dist/*.whl
python tests/python_adapter.py
```

```python
from brdocs import validate_many

validate_many("cpf", ["100.000.987-44", "10000098745", None])
# [True, False, None]
validate_many("cnpj", ["12.ABC.345/01DE-35", "11222333000181"])
# [True, True]
```

The [adapter](python/brdocs/__init__.py) accepts strings or `None`, returns results in order and starts one process per batch of up to 10,000 rows. Pass `binary="/absolute/path/to/brcheck"` outside this directory. A CR or LF inside a Python record returns false to preserve line boundaries. Missing binaries, process failures and malformed replies raise errors.

### From PySpark or Databricks

[Follow the cluster setup](docs/databricks.md) or [import the notebook](examples/databricks.py). The example targets dedicated Linux workers that permit approved native executables. We tested local PySpark and the notebook's transformation with synthetic rows. Execution on managed Databricks remains unverified.

```python
from brdocs.spark import add_validation

silver = add_validation(
    bronze, "cnpj", "cnpj",
    binary="/Volumes/main/default/brdocs/v0_3_0/brcheck",
    sha256="d04a9d9ef5db64657ce617cce4b2264b2456d7212afda88cd09c4fd4fac491d8",
)
```

The original column stays intact. The adapter adds `cnpj_valid` and `cnpj_rule`. Write these together to a controlled Delta snapshot. Later jobs can read the stored decision if the exact input, rule and trusted provenance still match. A Python Boolean does not carry Rattle's proof. Changing the identifier or the rule requires a fresh decision.

## Local performance

Median milliseconds per 100,000 records over nine rounds. All three standalone programs read identical UTF-8 bytes and emitted identical verdicts. Lower is faster.

| Standalone program | CPF | CNPJ |
| --- | ---: | ---: |
| C, GCC 14.2 with `-O3` | 12.66 | 23.22 |
| Rattle native executable | 37.50 | 60.26 |
| CPython 3.12.16 | 310.33 | 426.38 |

C finished first. The native Rattle program processed CPF **8.28×** and CNPJ **7.08×** as fast as this standalone Python program. In a separate in-memory Python test, the batch adapter achieved **2.47×** and **3.29×** the throughput of the Python function. For a single ID the Python function was faster.

These measurements include implementation and I/O choices. They do not establish a language ranking or predict cluster performance. Rust was not benchmarked. See [code, environment, raw samples and reproduction steps](benchmarks/README.md).

## Repository map

| Path | Responsibility |
| --- | --- |
| [digits](digits/src/lib.rt) | Check-digit arithmetic and [independent weight formulas](digits/specs/Lib.antt) |
| [documents](documents/src/lib.rt) | Typed CPF and CNPJ values, normalization, masks, decisions and formatting |
| [cli](cli/src/main.rt) | Native entry point, mode selection, input and output |
| [python/brdocs](python/brdocs) | Standard-library Python adapter and optional Spark integration |
| [examples](examples) | Databricks notebook |
| [tests](tests) | Differential tests, intentional build failures and Spark integration |
| [benchmarks](benchmarks) | Equivalent C and Python baselines, measurement scripts and raw results |

## Rebuild and check the proofs

Use Bash on x86-64 Linux with AVX2. Plan for 16 GiB of memory, about 20 GB of free space and a network connection for setup and the initial build. On Debian or Ubuntu, install the prerequisites with `sudo apt install build-essential git ca-certificates curl python3 zstd`.

The quick path trusts a **third-party compiler and precomputed upstream proof results** from [rattleup](https://github.com/mikamika06/rattleup/releases/tag/rattle-3237c1496). Review [setup-community](setup-community) before opting in. The archive alone is about 882 MiB. The script pins the source revision and checks SHA-256 hashes. These identify the expected files and do not authenticate their publisher. A [source build](#build-from-source) is also available.

```bash
git clone --branch v0.3.0 https://github.com/esdrasrocha/rattle-br-docs.git
cd rattle-br-docs
./setup-community --trust-community-build
source ./out-env.sh
./lab test
./out/brcheck demo
./lab negative
```

Setup installs tools in a fresh sibling directory named `rattle-br-tools`. Set `BRDOCS_TOOLS` before setup to choose a different empty directory. In a fresh shell, run `source ./out-env.sh` again before using `./lab`. Use `./lab build` to compile without running the Python test suite.

For the Python adapter, use a virtual environment and run `python -m pip install .` from the clone. To produce a wheel for Databricks, run `python -m pip wheel . --no-deps -w dist`. Use the digest of your approved build in the notebook if it differs from this release.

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

The parser trims outer ASCII whitespace, uppercases ASCII letters and rejects repeated single-character IDs, misplaced punctuation and partially applied masks. Letters are valued by their uppercase ASCII code minus 48, so A is 17 and Z is 42. These are local parsing rules. Additional issuance restrictions are outside the experiment.

## How the pieces fit

The [demo](cli/src/main.rt) uses the [documents library](documents/src/lib.rt) like this.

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

The [specification](documents/specs/Lib.antt) describes the accepted text. The [Rattle library](documents/src/lib.rt) declares the contracts, and the [AnTT proofs](documents/proofs/Lib.antt) supply the arguments the automatic tactic needs. The library is marked `#![total]`. The checks apply to all inputs in the contracts, subject to the [toolchain assumptions](#build-from-source).

| Component | Guarantee |
| --- | --- |
| [Arithmetic](digits/src/lib.rt) | Each result agrees with the [explicit weight rows](digits/specs/Lib.antt) and is below 100. The integer 3 represents the digit pair 03. |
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

The [CLI](cli/src/main.rt) uses Rattle's Rust dialect. Tests cover argument dispatch, UTF-8 line handling, printing and the demo. The functional proofs end at the library's returned value. The Python adapters, Spark execution and C baseline are outside these proofs. The native executable runs without Python.

## How the checksum works

For `100000987`, the CPF weighted sums are 84 and 117. Both leave remainder 7 modulo 11, so both check digits are 4. For each sum the digit is zero when the remainder is 0 or 1, and 11 minus the remainder otherwise.

The specification lists both weight rows explicitly. The implementation computes the first weighted sum once. For CPF, adding the sum of the base digits increases every weight by one. For CNPJ, the fifth weight wraps from 9 to 2, so the code also subtracts eight times the fifth value. Both calculations then add twice the first check digit to obtain the second weighted sum. Rattle checks the shortcut against the explicit rows. A mistake shared by the specification and implementation could still pass.

## Break it on purpose

`./lab negative` builds a good baseline, then changes temporary copies of the source. Each experiment must fail with a specific diagnostic. See [the mutation script](tests/negative.sh) and the matching logs under `out/`.

| Change | What catches it | Log |
| --- | --- | --- |
| Replace `8 * e` with `7 * e` in the CNPJ shortcut. | The explicit weight formula. Base `000830000000` would give 19 instead of 11. | `wrong-weight.log` |
| Pass exported text directly to `register_person`. | The type checker expects `&Cpf` and receives `&str`. | `raw-text.log` |
| Reverse the CPF check-digit comparison. | The CPF decision contract. | `inverted-cpf.log` |
| Reverse the CNPJ check-digit comparison. | The CNPJ decision contract. | `inverted-cnpj.log` |
| Subtract 31 instead of 32 when uppercasing ASCII letters. | The byte normalization contract. | `wrong-case-fold.log` |
| Skip the repeated-CPF check. | The type invariant rules out a value such as eleven zeros, even though the checksum matches. | `missing-repetition-check.log` |

`./lab test` checks **4,389 CPF rows and 4,638 CNPJ rows**. It tries all 100 possible suffixes for each of five fixed bases, malformed masks, invalid character boundaries, leading zeros and 1,000 seeded examples per type with both masked and compact forms and two altered suffixes. The [reference calculation](tests/check.py) walks right to left and uses `(10 * total % 11) % 10`. Proof checking happens at build time. A running program only evaluates the validation logic for the current input.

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


## Add a new verified component

See [the contributor guide](CONTRIBUTING.md) for the steps from a rule to a reusable type. Reproduction requires no AI account, API key or paid agent add-on. Compute and storage costs depend on your environment.

## License

Original project code is available under the [MIT License](LICENSE). Rattle, AnTT and third-party components retain their respective licenses. The Linux release includes upstream notices.
