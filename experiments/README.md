# Reuse experiment · the day CNPJ began to accept letters

[Quick start](../README.md#run-it-from-a-clone) · [Proofs](../docs/verification.md) · [Stored decisions in PySpark](../docs/pyspark.md)

**Question.** A table holds one million CNPJ decisions made under the digits-only rule. The rule now accepts letters in the first twelve positions. Which rows have to be checked again?

**Answer.** Only the rows whose text contains a letter. A machine-checked proof says every other row keeps its answer, and the measured run agrees on every row.

## Run it

Follow the [clone commands](../README.md#run-it-from-a-clone) first. The script needs nothing else and takes about half a minute.

```bash
python experiments/cnpj_reuse.py
```

```text
1,000,000 synthetic rows · 80,435 decisions differ between the old and the new rule
strategy      rows checked again   share  median time  same answers as full
full                   1,000,000  100.0%       1.28 s  yes
same build             1,000,000  100.0%       1.42 s  yes
certificate               98,923    9.9%       0.39 s  yes
```

| Strategy | What it does |
| --- | --- |
| `full` | Checks every row again with the new rule. |
| `same build` | Keeps a stored decision only when the same executable made it. This is what [`can_reuse`](../docs/pyspark.md) does today, so any rule change means every row. |
| `certificate` | Checks again only the rows whose text contains a letter and keeps the stored answer for the rest. |

The script stops with an error if any strategy gives an answer different from `full`.

## Recorded run

One million rows per line, median of five runs, on two cores of an Intel Xeon at 2.80 GHz with Python 3.13. Change the share with `--letters`.

| Rows drawn with letters | Decisions that changed | Rows checked again with the certificate | `full` | `same build` | `certificate` |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0% | 0 | 0 | 1.45 s | 1.66 s | 0.25 s |
| 1% | 7,935 | 9,788 | 1.39 s | 1.46 s | 0.24 s |
| 10% | 80,435 | 98,923 | 1.28 s | 1.42 s | 0.39 s |
| 50% | 403,003 | 495,500 | 1.36 s | 1.46 s | 1.03 s |

The rows checked again follow the share of texts with letters. Looking for a letter in a million texts costs about a quarter of a second, which is the floor of the certificate strategy. Check digits are cheap to compute, so the time saved is small in absolute terms. This run does not measure a costly rule.

## Why skipping is safe

[CnpjReuse.antt](CnpjReuse.antt) writes the old rule, `parseNumeric`, next to the rule in [documents/specs/Lib.antt](../documents/specs/Lib.antt), `parseCnpj`. The old rule has the same lengths, mask and check digits and accepts digits only. The theorem `keeps-decision` says that for every byte sequence with no ASCII letter among its first 18 bytes, both rules return the same result. The script looks for a letter anywhere in the text, so it marks at least those rows.

The proof needs only the AnTT checker, built from the [pinned Rattle revision](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56) with `cargo build --release -p antt`. The Rattle compiler is not involved.

```bash
python3 experiments/check_proof.py --antt-lib /path/to/rattle/antt/lib
```

The last line should read `ACCEPTED · the certificate holds for the CNPJ specification in this checkout`. The check reads the specification files of your checkout, so a later change to the CNPJ rule that breaks the theorem is refused. Four deliberate weakenings were refused here: a test that skips one byte, a test that misses the letter A, a test that ignores lowercase letters and an old rule that skips the last check digit.

## What this does not show

- **The old rule is a model.** This project never shipped a digits-only release. The old rule is the textbook calculation, written once in Python and once in AnTT. The two agreed on a sample of 3,000 texts, and the Python version agreed with the v0.8.0 executable on 400,000 hostile texts without letters.
- **The proof starts after trimming.** It covers the parser on trimmed bytes. Trimming and the Python adapter are the same code for both rules and are tested, not proved.
- **The stored table is trusted.** The theorem assumes each stored decision really came from the old rule. A damaged table defeats it.
- **The proof is outside the release build.** AnTT checked it on its own. It is not one of the contracts the Rattle compiler checks when the executables are built.
- **One machine, synthetic data, one cheap rule.**
