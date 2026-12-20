![RattleBlocks · CPF and CNPJ in Rattle](docs/banner.svg)

# RattleBlocks

[Try the document demo](https://esdrasrocha.github.io/rattleblocks/#documents) · [Read the Rattle code](documents/src/lib.rt) · [Inspect the AnTT proofs](documents/proofs/Lib.antt) · [Run locally](#run-it-from-a-clone)

**Can we change how a check digit is calculated and prove the answer stays the same?** I’m [Esdras Rocha](https://github.com/esdrasrocha), a data engineer in Brazil. I kept seeing the same validation rules rewritten in SQL, Python and Spark. I wanted to write a rule once, specify exactly what it accepts and let other code reuse the checked result.

This experiment uses [Anthropic’s Rattle](https://github.com/anthropics/rattle) and AnTT to explore two Brazilian identifiers. **CPF** identifies individuals. **CNPJ** identifies organizations and can include letters in its first twelve positions. Both end in two decimal check digits.

| Example input | Result | Why |
| --- | --- | --- |
| `100.000.987-44` | `VALID` | Both CPF check digits match. |
| `100.000.987-45` | `INVALID` | Only the final digit changed. |
| `11.222.333/0001-81` | `VALID` | Numeric CNPJ. |
| `12.ABC.345/01DE-35` | `VALID` | Alphanumeric CNPJ with decimal check digits. |
| `12.ABC.345/01DE-3Z` | `INVALID` | A letter occupies a check-digit position. |

> **Independent research experiment.** Use synthetic inputs. A passing result establishes structural validity under the written rules. No Receita Federal lookup, proof of ownership, production certification or affiliation with Anthropic.

## What Rattle checks

In the [CPF parser](documents/src/lib.rt#L132-L137), `ensures` ties the returned value to the AnTT specification for every input covered by the contract.

```rattle
pub fn parse(text: &str) -> Option<Cpf>
    ensures parsed { specs.Parsed specs.parseCpf text.now result }
{
    let clean = text.trim_ascii();
    Self::parse_clean(clean.as_bytes())
}
```

The [CNPJ specification](digits/specs/Lib.antt#L19-L22) lists two rows of weights. The [Rattle implementation](digits/src/lib.rt#L40-L51) computes one weighted sum and reuses it. This is its final expression, where `e` is the fifth value.

```rattle
pair(first, first + sum - 8 * e)
```

Adding the sum increases every weight by one. The fifth weight needs to go from 9 to 2, so the code corrects 10 back to 2. **Change 8 to 7** and the base `000830000000` would end in `19` instead of `11`. The build rejects that change because the implementation would violate its `ensures formula` contract. [See the deliberate change](tests/negative.sh#L6-L25).

The [document types](documents/src/lib.rt) also let a function require a checked `Cpf` or `Cnpj`. Code holding a checked value can use it again. Exporting it as text loses the type. The [formatting proof](documents/proofs/Lib.antt) shows that parsing the canonical text recovers the same normalized value, including leading zeros.

## Run it from a clone

On Linux x86-64 with AVX2, use Git, Bash, curl, unzip and sha256sum. The [helper](tools/get-brcheck.sh) verifies the pinned release archive and extracts the native `brcheck` executable. No Python installation or compiler is required for this path.

```bash
git clone https://github.com/esdrasrocha/rattleblocks.git
cd rattleblocks
bash tools/get-brcheck.sh
printf '%s\n' '100.000.987-44' '100.000.987-45' | ./out/brcheck cpf
printf '%s\n' '11.222.333/0001-81' '12.ABC.345/01DE-35' '12.ABC.345/01DE-3Z' | ./out/brcheck cnpj
```

Expect `VALID` then `INVALID` for CPF, and `VALID`, `VALID`, `INVALID` for CNPJ. Run `./out/brcheck demo` to see the typed values used by two example consumers.

## What is proved, and what is only tested

Rattle checks the arithmetic, parsing, type invariants, formatting and returned verdict against the [written specifications](documents/specs/Lib.antt) at build time. The CLI, Python and Spark integrations have separate tests. Running the executable evaluates each input without repeating the proof.

- **Test the executable** with `python3 tests/check.py out/brcheck`. The current [independent reference](tests/check.py) checks 4,389 CPF cases and 4,641 CNPJ cases.
- **Check the contracts** after [setting up the toolchain](docs/verification.md#rebuild-and-check-the-proofs). Run `./lab documents` to build these two rules, test the executable and confirm that the compiler rejects six deliberate mistakes. Five violate contracts and one passes raw text where a typed CPF is required.

## Known limits

The release used a third-party compiler build and cached upstream results. This project’s contracts were checked locally. A shared mistake in the specification and the implementation can still pass. [Build assumptions](docs/verification.md#build-from-source) · [Scope and limitations](docs/scope.md)

## Use the same rules in Python

With an active Python 3.10+ virtual environment, run `python -m pip install -r requirements-demo.txt` from the clone. The release filename retains the original name `rattle_br_docs`.

```python
from rattleblocks import validate_many

assert validate_many("cpf", ["100.000.987-44", "10000098745", None]) == [True, False, None]
assert validate_many("cnpj", ["12.ABC.345/01DE-35", "11222333000181"]) == [True, True]
```

## Start from a ZIP

Extract the [offline demo ZIP](https://github.com/esdrasrocha/rattleblocks/releases/download/v0.8.0/rattleblocks-0.8.0-demo.zip) and open the directory containing `requirements-offline.txt`. The ZIP keeps the original v0.8.0 documentation. [Checksums and other downloads](docs/reproduce.md#from-a-zip)

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --no-index -r requirements-offline.txt
python -m rattleblocks doctor
python examples/cases.py
```

## Other experiments

The [full catalog](docs/catalog.md) includes eleven more examples, from join checks to cent allocation. The v0.8.0 release still supports 13 rules in Python and 12 in [PySpark](docs/pyspark.md).

[Build a pipeline](https://esdrasrocha.github.io/rattleblocks/#builder) · [Run the full suite](docs/reproduce.md) · [Release self-review](docs/release-review.md) · [Benchmarks](benchmarks/README.md) · [Contribute](CONTRIBUTING.md) · [MIT for original code](LICENSE)
