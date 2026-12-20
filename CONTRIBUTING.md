# Contribute to RattleBlocks

RattleBlocks is an independent experiment with two rules, CPF and CNPJ. The most useful contribution is a synthetic example that gets the wrong answer. [Open an issue](https://github.com/esdrasrocha/rattleblocks/issues/new/choose) and include the input, the expected result and the actual result. A design note or a pointer to an official rule text is welcome too.

Use synthetic data only. Do not share secrets, credentials, private logs or customer data. For a vulnerability, request a private channel in an issue without posting details.

## Check a change without the compiler

Follow the [clone commands](README.md#run-it-from-a-clone), then run the suite.

```bash
python tools/reproduce.py
```

Add `--spark` after installing the [optional PySpark packages](docs/pyspark.md#reproduce-locally). A change to the guides, the tests or the Python adapter needs nothing else.

## Change the Rattle code

1. **Start from the rule text.** Cite the official source. Write down accepted and refused examples, including leading zeros, masks, letter case and whitespace.
2. **Change the [specification](documents/specs/Lib.antt) first, then the [code](documents/src/lib.rt).** Keep them independent enough that a mistake in one does not hide in the other.
3. **Build and test.** Follow [Compile it with Rattle](README.md#compile-it-with-rattle). `./lab test` and `./lab negative` must pass.
4. **Add cases to [tests/check.py](tests/check.py).** The oracle there is written separately from the Rattle code. Keep it that way.
5. **Review the new executable.** Replace `python/brdocs/native/brcheck` and its SHA-256 in [catalog.json](python/brdocs/catalog.json) and [the package](python/brdocs/__init__.py) only after the tests pass. Bump a policy identifier when accepted inputs or decisions change.

By contributing, you agree that original code is under the [MIT License](LICENSE).
