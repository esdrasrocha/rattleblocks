![RattleBlocks · CPF and CNPJ in Rattle](docs/banner.svg)

# RattleBlocks

**Can we simplify the CNPJ formula and prove it still gives the same two digits?** This experiment uses [Anthropic’s Rattle](https://github.com/anthropics/rattle) to check two Brazilian identifiers, CPF for individuals and CNPJ for organizations.

[Try the recorded examples](https://esdrasrocha.github.io/rattleblocks/#documents) · [Read the Rattle code](rattle/) · [Check the proofs](#check-the-proofs) · [Download main as a ZIP](https://github.com/esdrasrocha/rattleblocks/archive/refs/heads/main.zip)

## Run it from a clone

Use Linux x86-64 with AVX2, Bash, curl, unzip and GNU coreutils. The first run [checks the download and the executable](tools/get-brcheck.sh) against pinned v0.8.0 hashes, then runs the native Rattle code. It needs no Python or compiler.

```bash
git clone https://github.com/esdrasrocha/rattleblocks.git
cd rattleblocks
./lab run
```

From the extracted **main ZIP**, run `bash lab run` in the folder containing `lab`. Both paths read the same [CPF](examples/cpf.txt) and [CNPJ](examples/cnpj.txt) files.

```text
CPF   100.000.987-44      VALID
CPF   100.000.987-45      INVALID
CNPJ  11.222.333/0001-81  VALID
CNPJ  12.ABC.345/01DE-35  VALID
CNPJ  12.ABC.345/01DE-36  INVALID
CNPJ  12.ABC.345/01DE-3Z  INVALID
```

In the second CPF, changing the final 4 to 5 breaks the checksum. CNPJ accepts letters in the first twelve positions. The final two must be decimal digits and match the calculation. Test a batch with `./out/brcheck cnpj < examples/cnpj.txt`. You get one verdict per line in input order.

> **Research only.** Use synthetic data. `VALID` means the input satisfies the written rules. There is no Receita Federal lookup, identity check or production certification.

## Check the proofs

The [AnTT specification](rattle/digits/specs/Lib.antt#L19-L22) spells out both rows of CNPJ weights. The [Rattle implementation](rattle/digits/src/lib.rt#L40-L51) reuses the first sum.

```rattle
pair(first, first + sum - 8 * e)
```

Adding `sum` increases each weight by one. The fifth weight must go from 9 to 2, so the code subtracts eight times the fifth value. **Change 8 to 7** and the base `000830000000` would produce `19` instead of `11`. Rattle rejects that change when checking the formula contract.

To reproduce it on `main`, [review the prerequisites and trust assumptions](docs/verification.md#rebuild-and-check-the-proofs). This setup uses a third-party compiler and cached upstream proofs. It checks this project’s contracts locally.

```bash
./setup-community --trust-community-build
source ./out-env.sh
./lab documents
```

Expect **9,030 test cases** and **six rejected changes** in temporary copies, including the [wrong weight](docs/verification.md#break-it-on-purpose). The compiler checks the contracts at build time. Each run evaluates the input without repeating those proofs. [See what the proofs cover](docs/scope.md).

## Why reuse a checked value?

I’m [Esdras Rocha](https://github.com/esdrasrocha), a data engineer in Brazil. I’ve seen the same rule rewritten in SQL, Python and Spark. Here a function can require a checked `Cpf`. Passing raw text to it fails at compile time. Run `./out/brcheck demo` to see what happens when a value crosses a text boundary.

[Python and PySpark](docs/README.md) · [Other experiments](docs/catalog.md) · [Contribute](CONTRIBUTING.md) · [MIT for original code](LICENSE)
