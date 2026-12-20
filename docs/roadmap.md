# Research notes · December 20, 2026

[CPF and CNPJ](../README.md) · [Guides](README.md) · [Catalog](catalog.md)

This is a curated catalog of first-party examples. The [release manifest](../python/brdocs/catalog.json) records each policy, platform artifact digest, proof scope and entry point. Opening the catalog page never submits a record. Use synthetic records for this experiment.

## Priorities after the ZIP review

1. Extend the clean ZIP test to a second compatible machine. Record the toolchain, sample outputs and failure logs for each release.
2. Extend the [cent-shift example](extra/pipeline.md) to stable row keys. Catch offsetting edits inside the same partition and define how to handle duplicate keys.
3. Compare Spark paths over multiple runs with controlled resources and more diverse keys. Include input and output costs before discussing deployment.

The [self-review](release-review.md) explains these priorities. The links below reflect a point-in-time review.

## Rattle ecosystem review

The review screened the titles of 153 distinct open pull requests returned by GitHub, then examined the most relevant proposals. This was a discovery pass, not a source audit. [Upstream](https://github.com/anthropics/rattle) describes the repository as an unmaintained research preview closed to contributions. No proposed changes were merged into the pinned toolchain here.

| Proposal | How it affects this project |
| --- | --- |
| [#382 · Bootstrap planning](https://github.com/anthropics/rattle/pull/382) | Time job planning separately from building the compiler and executing a rule. |
| [#369](https://github.com/anthropics/rattle/issues/369) and [#64](https://github.com/anthropics/rattle/issues/64) | Keep deliberate mistakes and check the diagnostic. Consider structured output if available on a future pin. |
| [#160 · rattlebell](https://github.com/anthropics/rattle/pull/160) | A community registry in alpha. Use immutable release URLs, per-rule IDs and digests locally. Evaluate registry export separately. |
| [#251 · List aggregation laws](https://github.com/anthropics/rattle/pull/251) | A possible foundation for verified counts across partitions and winning subsets. Current formulas work on the pinned revision. |
| [#108 · JSON diagnostics](https://github.com/anthropics/rattle/pull/108) | Useful for future machine-readable evidence. Today negative tests require a failing build and a specific diagnostic. |
| [#252 · Checker reproducibility](https://github.com/anthropics/rattle/pull/252) | Track the compiler revision and separate the proof assumptions from artifact checksums. Independent rebuilds remain desirable. |
| [#305](https://github.com/anthropics/rattle/pull/305), [#306](https://github.com/anthropics/rattle/pull/306) and [#297](https://github.com/anthropics/rattle/pull/297) | Reject incomplete streams and failed processes. Publish actual samples and repeat counts. |
| [#313 · Calls from the Rust dialect](https://github.com/anthropics/rattle/pull/313) | The [finance CLI](../rattle/extra/fincli/src/main.rt) checks its preconditions and uses a proof tactic for the guarded call. |

## Eight community projects worth exploring

| Project | Useful idea |
| --- | --- |
| [awesome-rattle-finance](https://github.com/henryzhangpku/awesome-rattle-finance) | Make financial examples discoverable through a searchable catalog. |
| [rattle-specgap](https://github.com/Mukkandi-Sridhar/rattle-specgap) | Challenge the specification with an independent oracle as well as implementation mutations. |
| [rattle-lens](https://github.com/Aschere1/rattle-lens) | Display proof boundaries alongside each contract. |
| [rattle-doctor](https://github.com/Zdgsd/rattle-doctor) | Check platform capabilities before asking users to install a toolchain. |
| [rattle-vs-python-etl](https://github.com/ravirs/rattle-vs-python-etl) | Explain the end-to-end job. Publish actual measurements separately from estimated performance. |
| [rattle-json-ratchets](https://github.com/MuncleUscles/rattle-json-ratchets) | Track parsing conformance and negative fixtures independently of speed. |
| [rattle-antt-benchmark](https://github.com/LF3551/rattle-antt-benchmark) | Keep test inputs and reproduction commands beside results. |
| [awesome-rattle](https://github.com/rattlelang/awesome-rattle) | Provide a small contribution path for reusable libraries and examples. |

## Candidates for the next release

These are ideas only. They do not ship in the current wheel.

| Scope | Candidate | First property to establish |
| --- | --- | --- |
| Brazil | [Pix payload](https://www.bcb.gov.br/estabilidadefinanceira/pix) | A length-prefixed field cannot consume the next field. Keep settlement and identity outside the parser. |
| Brazil | [Boleto](https://portal.febraban.org.br/pagina/3425/33/pt-br/layout-febraban) | Under one pinned layout, conversion from barcode to payment line and back preserves the represented fields. |
| Brazil | [CET disclosures](https://bcb.gov.br/estabilidadefinanceira/exibenormativo?numero=4881&tipo=Resolu%C3%A7%C3%A3o+CMN) | Reconcile dated cash flows under a named rule edition. Establish conditions for rate existence and a bounded residual. |
| Brazil | NF-e extension | Support CPF issuers as a separate profile and prove the mapping from raw bytes to each field. |
| Global | Price and SAC schedules | Define rounding per period, interest convention, final adjustment, zero-rate behavior and principal conservation. |
| Global | Compound interest and bond accrual | Fix scale, day-count convention, supported rates and overflow bounds. Prove a bound on cumulative rounding error. |
| Global | Deterministic deduplication | Extend the [left join model](extra/join.md) with composite keys, explicit ordering, conflict reporting and effective dates. [Coverage checks](extra/join.md#the-counterexample) shipped in v0.7.0. |
| Global | Row-level reconciliation | Extend [the partition checks](extra/pipeline.md) to compare stable keys and values even when aggregate counts and sums agree. |
| Global | Name similarity | Verify edit distance on a specified normalization. Similarity alone cannot identify an individual. |
| Global | [ISO 6346](https://www.iso.org/standard/83558.html) | Identify malformed freight container codes before a logistics join. |

A future third-party listing should declare ownership, dependencies, independent review, version history, source provenance and proof replay instructions. No third-party submissions are installed automatically.

## Related discussions on join guarantees

- [Rattle issue 24](https://github.com/anthropics/rattle/issues/24) raises the difficulty of reviewing specifications. The [join example](extra/join.md#the-counterexample) lets a business reviewer challenge a rule before reading a proof.
- [Discussion with a Rattle creator](https://news.ycombinator.com/item?id=50958822) asks how higher-level properties can capture developer intent. The two aggregate guarantees target different failures in one report.
- [Rattle issue 90](https://github.com/anthropics/rattle/issues/90) asks how changing contracts affects downstream callers. This example proves one implication and keeps the stronger policy optional. It does not implement a general semantic version checker.
- [Upstream threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md) describes assumptions about the toolchain and machines. Our [build notes](verification.md#build-from-source) record which checks were reused.
