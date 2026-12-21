![RattleBlocks · CPF and CNPJ in Rattle](docs/banner.svg)

# RattleBlocks

**We test our data. But who verifies the code that validates it?**

I built this experiment to see whether [Anthropic’s Rattle](https://github.com/anthropics/rattle) could verify the rules I use in data pipelines. It starts with two Brazilian identifiers, CPF for individuals and CNPJ for organizations.

| Synthetic CNPJ | What changed? | Native result |
| --- | --- | --- |
| `12.ABC.345/01DE-35` | Starting example | `VALID` |
| `12.LBC.345/01DE-35` | A → L | `VALID` |
| `12.ABC.345/01DE-36` | Last digit 5 → 6 | `INVALID` |

**Why does L pass?** Its value is 11 higher than A. Both weighted sums change by multiples of 11, leaving the check digits unchanged. [Follow the arithmetic](docs/verification.md#why-a-and-l-share-the-same-check-digits).

Rattle checks that our optimized calculation agrees with the written formula. Two different inputs can share the same ending. A passing checksum says nothing about registration with Receita Federal.

[Switch between A and L](https://esdrasrocha.github.io/rattleblocks/#documents) · [Read the Rattle code](rattle/) · [Check the proofs](#check-the-proofs) · [Download main as a ZIP](https://github.com/esdrasrocha/rattleblocks/archive/refs/heads/main.zip)

## Run it from a clone

Use Linux x86-64 with AVX2, Bash, curl, unzip, grep, awk, /dev/fd and GNU coreutils. The first run [checks the download and the executable](tools/get-brcheck.sh) against pinned v0.8.0 hashes, then runs the native Rattle code. It needs no Python or compiler.

```bash
git clone https://github.com/esdrasrocha/rattleblocks.git
cd rattleblocks
./lab doctor   # Check local tools without downloading anything
./lab run
```

From the extracted **main ZIP**, run `bash lab doctor` and `bash lab run` in the folder containing `lab`. Both paths read the same [CPF](examples/cpf.txt) and [CNPJ](examples/cnpj.txt) files.

```text
CPF   100.000.987-44      VALID
CPF   100.000.987-45      INVALID
CNPJ  11.222.333/0001-81  VALID
CNPJ  12.ABC.345/01DE-35  VALID
CNPJ  12.ABC.345/01DE-36  INVALID
CNPJ  12.ABC.345/01DE-3Z  INVALID
```

In the second CPF, changing the final 4 to 5 breaks the checksum. CNPJ accepts letters in the first twelve positions. The final two must be decimal digits and match the calculation.

For your own synthetic file, run `./lab cpf < examples/cpf.txt` or `./lab cnpj < examples/cnpj.txt`. Expect one verdict per UTF-8 line in input order. `INVALID` is a normal result. A [failed batch](docs/verification.md#check-a-file-or-a-single-value) returns a nonzero status. `./lab run` takes no arguments.

> **Research only.** Use synthetic data. `VALID` means the input satisfies the written rules. There is no Receita Federal lookup, identity check or production certification.

## Check the proofs

The [AnTT specification](rattle/digits/specs/Lib.antt#L19-L22) spells out both rows of CNPJ weights. The [Rattle implementation](rattle/digits/src/lib.rt#L40-L51) reuses the first sum.

```rattle
pair(first, first + sum - 8 * e)
```

Adding `sum` increases each weight by one. The fifth weight must go from 9 to 2, so the code subtracts eight times the fifth value. **Change 8 to 7** and the base `000830000000` would produce `19` instead of `11`. Rattle rejects that change when checking the formula contract.

The upstream estimate of [4–6 hours](docs/verification.md#build-from-source) covers building the compiler itself. You can run the examples and check files without building it.

To reproduce the proof check on `main`, [review the prerequisites and trust assumptions](docs/verification.md#rebuild-and-check-the-proofs). This setup uses a third-party compiler and cached upstream proofs. It checks this project’s contracts locally.

```bash
./setup-community --trust-community-build
source ./out-env.sh
./lab documents
```

Expect **9,030 test cases** and **six rejected changes** in temporary copies, including the [wrong weight](docs/verification.md#break-it-on-purpose). The compiler checks the contracts at build time. Each run evaluates the input without repeating those proofs. [See what the proofs cover](docs/scope.md).

## Why reuse a checked value?

I’m [Esdras Rocha](https://github.com/esdrasrocha), a data engineer in Brazil. I’ve seen the same rule rewritten in SQL, Python and Spark. Here a function can require a checked `Cpf`. Passing raw text to it fails at compile time. Run `./out/brcheck demo` to see what happens when a value crosses a text boundary.

[Python and PySpark](docs/README.md) · [Other experiments](docs/catalog.md) · [Contribute](CONTRIBUTING.md) · [MIT for original code](LICENSE)
