# Release history

## 0.9.0 · CPF and CNPJ only

Not tagged yet.

- The project now holds two rules, CPF and CNPJ. The Rattle sources in `digits`, `documents` and `cli` are unchanged, and so is the executable built from them. Policy identifiers stay `brdocs/cpf/v1` and `brdocs/cnpj/v1`.
- A clone installs with `python -m pip install .`. The [executable](python/brdocs/native) and the upstream licence notices are part of the repository.
- `./lab test` reports whether a fresh build is byte-identical to the shipped executable.
- [Reuse experiment](experiments/README.md). When the CNPJ rule gains letters, a proof checked with AnTT shows that only rows containing a letter need a new decision.
- Removed: NF-e, IBGE, CNAB 240, GTIN, ISBN-13, bank checks, cent allocation, join and delivery checks, the password policy, Mega-Sena, the contract generator, the catalog page and the release tooling.

## 0.8.0 and earlier

Thirteen rules, a catalog page and offline release files. See the [v0.8.0 tag](https://github.com/esdrasrocha/rattleblocks/tree/v0.8.0) and [its change list](https://github.com/esdrasrocha/rattleblocks/blob/v0.8.0/CHANGELOG.md).
