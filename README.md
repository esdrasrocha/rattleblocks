# Brazilian document checks in Rattle

Can a program check a Brazilian tax ID once and reuse the validated value across functions? This experiment uses [Rattle and AnTT](https://github.com/anthropics/rattle) to explore that question for CPF (individuals) and numeric or alphanumeric CNPJ (organizations).

The arithmetic has machine-checked contracts. The parser returns distinct types for people and businesses. Try changing a weight or passing raw text to a consumer and see where the build stops.

**Scope.** `VALID` means the text meets this project's input rules and its check digits match. A checksum cannot establish issuance, ownership, identity or registration status. The program runs offline and never contacts a registry. This is a research prototype. Use example data in an isolated environment.

## Run the experiment

Use Bash on x86-64 Linux with AVX2. Plan for 16 GiB of memory, about 20 GB of free space and a network connection for setup and the initial build. On Debian or Ubuntu, install the prerequisites with `sudo apt install build-essential git ca-certificates curl python3 zstd`.

The quick path trusts a **third-party compiler and precomputed upstream proof results** from [rattleup](https://github.com/mikamika06/rattleup/releases/tag/rattle-3237c1496). Review [setup-community](setup-community) before opting in. The archive alone is about 882 MiB. The script pins the source revision and checks SHA-256 hashes. These identify the expected files and do not authenticate their publisher. A [source build](#build-from-source) is also available.

```bash
git clone https://github.com/esdrasrocha/rattle-br-docs.git
cd rattle-br-docs
./setup-community --trust-community-build
source ./out-env.sh
./lab test
./out/brcheck demo
./lab negative
```

Setup installs tools in a fresh sibling directory named `rattle-br-tools`. Set `BRDOCS_TOOLS` before setup to choose a different empty directory. In a fresh shell, run `source ./out-env.sh` again before using `./lab`. Use `./lab build` to compile without running the Python test suite.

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

## Which claims are checked?

| Layer | Evidence | Boundary |
| --- | --- | --- |
| [Check digits](digits/src/lib.rt) | Rattle checks totality, equality to [AnTT formulas](digits/specs/Lib.antt) and a result below 100 for every tuple of 9 or 12 input bytes. | A number such as 3 encodes the pair 03. The formulas assume the caller supplied the intended numerical values. |
| [Document types](documents/src/lib.rt) | The compiler enforces distinct parameter types. Tests exercise parsing, masks, normalization and final digit comparison. | The parser's functional correctness has no end-to-end proof. |
| [CLI](cli/src/main.rt) | Tests run the compiled executable, including the demo, bad arguments, CRLF and a missing final newline. | No registry lookup or production safety claim. |

The arithmetic uses Rattle contracts and the [default AnTT proof tactic](digits/proofs/Lib.antt). The parser and CLI use Rattle's Rust dialect. Python is only a test driver and independent reference calculation. No Python interpreter is needed to run the built executable.

For `100000987`, the CPF weighted sums are 84 and 117. Both leave remainder 7 modulo 11, so both check digits are 4. For each sum the digit is zero when the remainder is 0 or 1, and 11 minus the remainder otherwise.

The specification lists both weight rows explicitly. The implementation computes the first weighted sum once. For CPF, adding the sum of the base digits increases every weight by one. For CNPJ, the fifth weight wraps from 9 to 2, so the code also subtracts eight times the fifth value. Both calculations then add twice the first check digit to obtain the second weighted sum. Rattle checks the shortcut against the explicit rows. A mistake shared by the specification and implementation could still pass.

## Break it on purpose

`./lab negative` first builds the working project. It then edits temporary copies and requires two specific build failures. Inspect `out/wrong-weight.log` and `out/raw-text.log` for the full diagnostics.

| Experiment | Expected result |
| --- | --- |
| Replace `8 * e` with `7 * e` in the CNPJ shortcut, leaving the specification intact. | The proof of `cnpj-returns-clause-formula` fails. For base `000830000000`, this change would give 19 instead of 11. |
| Pass `exported.as_str()` to `register_person`. | The compiler reports `expected &Cpf, found &str`. |

`./lab test` checks **3,027 CPF rows and 3,029 CNPJ rows**. Each suite includes 1,000 reproducible generated bases and two altered check-digit variants per base, plus fixed cases. The [reference implementation](tests/check.py) walks the input from right to left and computes each digit as `(10 * total % 11) % 10`. These tests exercise the surrounding program and complement the proof. Neither tests nor proofs are rerun for each incoming document.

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
