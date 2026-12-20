---
name: rattle-contracts
description: Turn a bounded integer rule or a fixed-width decimal Modulo 11 rule into a typed Rattle constructor, an AnTT predicate, a proof tactic and executable examples. Use for custom validation contracts, acceptance/rejection specifications, and checks against inverted decisions.
---

# Rattle contracts

Translate the user's rule into a small, reviewable JSON object. Confirm the meaning of ambiguous bounds, normalization and missing values before encoding them. Use synthetic examples from the user or their published rule, including one boundary that must fail. Never infer an official policy from a few examples.

Use a new output directory. Run the bundled script relative to this file. Python 3.10+ is enough to generate source.

    python3 scripts/generate.py rule.json --out out/my_rule

Accept exactly one of these shapes. Use 1–40 lowercase ASCII characters, starting with a letter, then letters, digits or underscores. Supply 1–16 examples in each of the accept and reject lists.

- Inclusive unsigned 32-bit interval. Example `{"name":"payment_days","kind":"range","min":1,"max":90,"accept":[1,30,90],"reject":[0,91]}`.
- Fixed array of normalized digits. Example `{"name":"parcel_code","kind":"mod11","weights":[5,4,3,2],"reject_repeated":true,"accept":["12343","00019"],"reject":["12344","00000"]}`. Supply 2–16 weights, each 1–99, from left to right. The last digit is zero for remainder 0 or 1 and 11 minus the remainder otherwise. The repeated-value policy applies to the full array. Keep JSON examples as digit strings to preserve leading zeros.

For a rule outside these shapes, describe the missing semantics and propose a handwritten specification, without silently simplifying it. This generator cannot replace the two-stage CPF/CNPJ parser or prove registry membership.

## Check the result

1. Use a trusted workspace built from the Rattle revision pinned in the script. If working in rattle-br-docs, use the project's documented setup. Set `RATTLE_WORKSPACE` to the pinned checkout’s rattle/ directory containing build/rattle. Loading `out-env.sh` from the project root does this for the community setup. Observe the build's trust assumptions.
2. Generate into a fresh directory with `--verify`. The script runs a full Bazel build and the agreed examples in a temporary package. It flips the decision in a separate build and checks the diagnostic. Leave the requested output intact.
3. Read `specs/Lib.antt`, `src/lib.rt`, and `proofs/Lib.antt`. Compare the mathematical rule to the user's intended policy and independently check edge cases. Specification and implementation share a generator, so correlated errors remain possible.
4. Report source generation, proof checking, examples and negative build separately. Never describe a preview or a failed build as verified. Do not weaken the contract, add axioms, skip checks or change expected results to force a pass. Report any open proof goal.
5. Explain that the proof covers normalized input values. Verify string parsing and serialization separately. Preserve the typed value inside Rattle or explicitly identify trust boundaries that require rechecking.
