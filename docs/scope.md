# Proof scope across the v0.8.0 catalog

[CPF and CNPJ](../README.md) · [Verification guide](verification.md) · [All experiments](catalog.md)

## What is proved, and what is only tested

A contract says that a Rattle function returns exactly what its specification says, for every input the contract covers. The rules differ in where that contract starts.

| The contract starts at | Rules | What it states |
| --- | --- | --- |
| The input text | `cpf`, `cnpj` | Trimming, masks, the accepted alphabet, repeated-digit rejection, both check digits, the formatting round trip and the returned `VALID` or `INVALID` |
| Values already parsed | `nfe`, `ibge`, `cnab240`, `gtin`, `isbn13`, `bank_pf`, `mega_sena` | The arithmetic or comparison on normalized values. A command-line wrapper reads the text first. That wrapper has no contract and is covered by tests only. |
| Counts and amounts the caller supplies | `left_join`, `reconcile`, `allocation`, `password_policy` | Output and unmatched rows per join key, count and cent differences per partition, exact division with the remainder conserved, and a fail-closed decision |

No proof covers any of the following.

- **The adapters.** Python and PySpark prepare the inputs, start the executables and read their answers. Tests cover this path.
- **The command-line wrappers.** They use Rattle's Rust dialect and carry no functional contracts.
- **The match between a specification and the real rule.** Most specifications are written at the same level as the code. A mistake shared by both passes the proof.
- **Your data.** A proved count identity says nothing about whether the counts came from the right snapshot or the right join key.

The tests add evidence of a different kind. A [separately written oracle](../tests/check.py) checks 9,030 CPF and CNPJ test cases on main against the executable. [SQLite](../tests/guards.py) is compared with the join model. Twenty deliberate defects in the code are [rejected at build time](verification.md#break-it-on-purpose). Those defects change the implementation and leave the specifications as they are.

## How the proofs were checked

The release executables were built with a prebuilt Rattle compiler published by a third party, [rattleup](https://github.com/mikamika06/rattleup/releases/tag/rattle-3237c1496), and with precomputed proof results for Rattle's own libraries. That build checked this project's own code. Building the whole toolchain from the official source needs about 32 GiB of memory and has not been done for this project. Read the result as checked with a third-party toolchain. The [verification guide](verification.md) lists the assumptions and the rebuild commands.

## Known limits

The input behaviours listed here were observed with the v0.8.0 wheel.

- **Platform.** Linux x86-64 with AVX2 only. Each call starts a native process, so check values in batches.
- **No reuse across releases.** [`can_reuse`](pyspark.md) accepts a stored decision only for the same input bytes, the same policy and the same executable. The version is part of the stored rule identifier. A version change invalidates that identifier.
- **Whitespace.** Outer spaces, tabs and form feeds are trimmed. The Python adapter rejects any CR or LF, even at the edges. The native CLI uses LF to separate records. Vertical tabs and non-breaking spaces are outside the trim set. Python's `str.strip()` removes more.
- **Malformed text.** A string that cannot be encoded as UTF-8, such as a lone surrogate, raises `UnicodeEncodeError` and stops the whole batch.
- **CNAB 240.** The contract covers the count identity only. Lot numbers are unchecked. A file whose lots are numbered 1 and 1, or 5 and 3, passes.
- **GTIN and ISBN.** Arithmetic only. `00000000` is a valid GTIN-8 here.
- **NF-e.** The month must be 01 to 12. The year is not checked, so `00` passes.
- **Reconciliation.** [`reconcile`](extra/pipeline.md) compares one row count and one sum per partition. Two edits that cancel inside the same partition go unnoticed.
- **Generated fixtures.** A row count overstates coverage. Of 2,500 generated rows per rule, `ibge` and `cnab240` hold 8 distinct inputs each, `password_policy` 36 and `left_join` 105. The replay prints the distinct count.
- **Speed.** In the [recorded runs](../benchmarks/README.md) the C reference was faster than the Rattle executable, and each Spark timing is a single run on one machine.
- **No outside review.** This project has no independent audit of the specifications against official rules. The [review of v0.8.0](release-review.md) is the project's own.
