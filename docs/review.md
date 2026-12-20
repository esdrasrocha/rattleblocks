# Three orders, zero customers, one passing check

[Quick start](../README.md#run-it-from-a-clone) · [Test report](release-review.md) · [All rules](catalog.md)

An experiment in specifying business intent with Rattle and AnTT. All inputs are synthetic. [Try the demo](https://esdrasrocha.github.io/rattleblocks/#join) · [Source](../examples/join.py) · [Proof](../guard/proofs/Lib.antt)

[Try a second counterexample with equal totals across days](pipeline.md)

## The counterexample

Choose **0** matches for A and leave **Include one match for B** unchecked. All three orders survive. The report still totals R$230. Every customer lookup failed.

The first contract promises that a left join with at most one match per group preserves row count. It works exactly as written. A finance team might also expect every order to point to a customer. Even checking the sum would miss this failure.

| Matches for A | Matches for B | SQL rows | Sum | Orders without a customer | No repetition | Complete coverage |
| ---: | ---: | ---: | ---: | ---: | --- | --- |
| 0 | 0 | 3 | R$230 | 3 | Pass | Fail |
| 1 | 0 | 3 | R$230 | 1 | Pass | Fail |
| 1 | 1 | 3 | R$230 | 0 | Pass | Pass |
| 2 | 1 | 5 | R$380 | 0 | Fail | Pass |
| 2 | 0 | 5 | R$380 | 1 | Fail | Fail |

The [ten recorded cases](join-demo.json) cover both settings for B and zero through four matches for A. SQLite computes the output count, sum in cents and missing matches using a non-null right key. Rattle computes the two counts from frequencies. [Local PySpark](../tests/spark_join.py) independently checks missing rows with a left anti join.

## What changed in the proof

1. [`outputRows` and `missingRows`](../guard/specs/Lib.antt) separately define output cardinality and unmatched left rows. [The implementation](../guard/src/lib.rt) must agree for all pairs of unsigned 32-bit counts.
2. [`refines-unique`](../guard/proofs/Lib.antt) proves by induction that exactly one matching right record per group implies at most one. `preserves-with-coverage` reuses the earlier `preserves-total` theorem.
3. `covers-all` proves that exactly one match per group implies zero missing rows. The aggregate theorems operate on finite lists of natural-number pairs. Neither proof constructs Spark's groups or checks business identity.

**Compatibility matters.** Requiring exactly one match as a new default would break valid optional lookups. A stronger assumption limits which inputs qualify. We keep the original policy and default Spark schema, and expose the extra count through `audit_join` and `coverage=True`. Callers decide whether to require coverage. [Integration guide](join.md).

## How a reader can challenge it

Install the [pinned wheel](../README.md#start-from-a-zip) in a matching checkout.

```bash
python examples/join.py
python tools/join_demo.py --check
python tests/guards.py
python tests/compatibility.py
```

The [compatibility check](../tests/compatibility.py) regenerates 1,260 rows, compares their byte hashes and policy IDs with the [v0.6.0 sample manifest](../tests/baseline-v0.6.0.json) and checks each answer with this wheel. The reference manifest came from the [previous release](https://github.com/esdrasrocha/rattleblocks/releases/download/v0.6.0/fixtures-v0.6.0.zip). This is finite regression evidence. General compatibility of arbitrary contracts remains open. A changed software build still invalidates a cached decision in the [reuse example](pyspark.md).

For a deeper test, [set up the compiler](verification.md) and run `./lab negative`. One change silently drops missing rows. The other skips a duplicate. Both must be rejected by their respective contracts.

## Where these questions came from

These are independent project choices inspired by public discussion. No upstream endorsement is implied.

- [Rattle issue 24](https://github.com/anthropics/rattle/issues/24) raises the difficulty of reviewing specifications. The table above lets a business reviewer challenge a rule before reading a proof.
- [Discussion with a Rattle creator](https://news.ycombinator.com/item?id=50958822) asks how higher-level properties can capture developer intent. The two aggregate guarantees target different failures in one report.
- [Rattle issue 90](https://github.com/anthropics/rattle/issues/90) asks how changing contracts affects downstream callers. This example proves one implication and keeps the stronger policy optional. It does not implement a general semantic version checker.
- [Upstream threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md) describes assumptions about the toolchain and machines. Our [build notes](verification.md#build-from-source) record which checks were reused.

**Next challenge for reviewers** · Suppose every order matches exactly one customer, but two customers have exchanged IDs. Both guarantees still hold. What independent data could establish the correct relationship? [Send a synthetic example](https://github.com/esdrasrocha/rattleblocks/issues/new/choose).
