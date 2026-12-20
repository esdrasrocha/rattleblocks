# Run CPF and CNPJ in Rattle

Start at the [repository root](../README.md). Pick the question you want to answer. Each row describes a separate experiment.

| Question | Run from the root | What you learn |
| --- | --- | --- |
| Can I run the demo here? | `./lab doctor` | Local checks only. |
| Can I check a file? | `./lab cnpj < examples/cnpj.txt` | [Batch behavior](verification.md#check-a-file-or-a-single-value) and [why A and L both pass](verification.md#why-a-and-l-share-the-same-check-digits). |
| Does this CNPJ pass? | `./lab run` | Six examples run through the released native CLI. [Open the sample inputs](../examples/cnpj.txt). |
| Can I pass a CPF to another function? | `./out/brcheck demo` after `./lab run` | [A typed value](../rattle/README.md) can be reused. A string must be parsed again. |
| Does the executable agree with a second calculation? | `python3 tests/check.py out/brcheck` after `./lab run` | An [independent reference](../tests/check.py) checks 9,030 cases. |
| Will the compiler catch a wrong weight? | `./lab documents` after [compiler setup](verification.md#rebuild-and-check-the-proofs) | Rattle checks the contracts and rejects [six deliberate changes](verification.md#break-it-on-purpose). |

[Inspect proof coverage](scope.md) · [Check the formula references](verification.md#formula-references) · [Run the browser examples](https://esdrasrocha.github.io/rattleblocks/#documents)

## Use the same executable from data pipelines

- [Python and the offline ZIP](reproduce.md#use-the-same-rules-in-python) cover installation and batch validation.
- [Python streaming](streaming.md) shows how to limit batch size.
- [PySpark](pyspark.md) shows when a decision can be reused across deliveries.
- [Synthetic data](reproduce.md#1-generate-a-dataset) lets you generate inputs and expected answers.

## Other experiments

The [catalog](catalog.md) lists the full set of 13 rules. Try [a duplicate customer in a join](extra/join.md), [a cent moved between days](extra/pipeline.md) or [splitting an amount exactly](extra/finance.md).

[Full test recipes](reproduce.md) · [Release review](release-review.md) · [Benchmarks](../benchmarks/README.md) · [Research notes](roadmap.md)
