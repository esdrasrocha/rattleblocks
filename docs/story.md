# The extra R$150

[Quick start](../README.md#start-from-a-zip) · [Test report](release-review.md) · [All rules](catalog.md)

*Esdras Rocha · A data engineer's experiment with Rattle*

Three orders worth R$100, R$50 and R$80 went into a query. The sales report came back with R$380. Every order had a valid amount. Every line of SQL ran successfully.

I designed that example around a problem I care about in data engineering. A team expects a customer table to have one row per customer. A second version of a customer appears, and suddenly a perfectly ordinary join counts two orders twice.

My first question was how to catch the extra R$150. My second was how to make the next pipeline inherit the same definition of a safe join.

## From a Brazilian identifier to a reusable contract

I started in Brazil with CPF and CNPJ. A SQL procedure and a Python function can both say they validate CNPJ and still disagree about letters, punctuation or leading zeros. A shared library helps. I also wanted a reader to see the precise promise each function makes, the evidence behind it and which version produced a decision.

The join example gave me a way to explain that idea without asking anyone to learn a new language first. Count matching rows per key. Zero matches preserves a left row. One preserves it too. Two copies it. The [Rattle function](../guard/src/lib.rt) makes that arithmetic explicit and the [AnTT proof](../guard/proofs/Lib.antt) lifts the preservation property to any finite list of groups.

Then I changed the implementation to let a second match slip through. The build rejected it. That is the part I would show a software engineer. To a data engineer, I would show what still needs checking. The counts have to come from the correct snapshots, use the same equality as the join and represent the business relationship we actually wanted.

## An invitation to review

The [RattleBlocks marketplace](https://esdrasrocha.github.io/rattleblocks/#join) has thirteen experimental rules. You can run the synthetic fixtures with a small Python wheel, inspect the contracts, or rebuild them under the [documented trust assumptions](verification.md#build-from-source).

The counterexample I most want is one that **passes the written contract but violates the business rule**. If you have one, [send a minimal synthetic example](https://github.com/esdrasrocha/rattleblocks/issues/new/choose). Include the expected answer, the reason and the policy version. That helps everyone who reuses the component.

## Short introduction for a technical community

> I made R$150 appear in a three-order sales report by duplicating one customer. Then I used Rattle and AnTT to prove when a left join preserves row count, and checked the model against SQLite and local PySpark. This grew out of my work as a data engineer in Brazil, where the same validation rule often lives in several pipelines. Try the [ten-case demo](https://esdrasrocha.github.io/rattleblocks/#join) and inspect the [proof](https://github.com/esdrasrocha/rattleblocks/blob/v0.8.0/guard/proofs/Lib.antt). What assumption would you challenge first? Independent, experimental and fully synthetic.

## A one-minute demo

1. Open the demo and choose **1**. Three orders, three output rows, R$230.
2. Choose **2**. Point out the two extra rows and R$150 in the report.
3. Choose **0**. The original total returns, yet no customer matched. A preserved count cannot prove customer coverage.
4. Choose **1** and include B. Now no order repeats and every order has a customer. Open **Inspect the rule** and show [the coverage proof](review.md). Ask how to detect a unique but incorrect match.
5. [Build a pipeline](https://esdrasrocha.github.io/rattleblocks/#builder). Show why moving one cent between days changes the decision while total revenue stays the same.
