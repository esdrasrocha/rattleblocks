# Release history

## After v0.8.0 · Documentation and tests

- [Audit the public ZIPs](docs/release-review.md), rerun the [clean installation and guide checks](docs/reproduce.md#5-repeat-the-installation-audit) and inspect [raw observations](benchmarks/v0.8.0). The release files, rules and policy identifiers are unchanged.
- The README now starts from a Git clone and states [where each contract starts](README.md#what-is-proved-and-what-is-only-tested), how the proofs were checked and the [known limits](README.md#known-limits). The guides say catalog instead of marketplace, and the v0.8.0 review is labelled as the project's own.
- [Three CNPJ cases](tests/check.py) reject letters in the check-digit positions and a character just below `A`. The executable already rejected them. [Fixture replay](tools/fixtures.py) prints the number of distinct inputs per rule.
- [Reuse experiment](experiments/README.md). When the CNPJ rule gains letters, a proof checked with AnTT shows that only rows containing a letter need a new decision. A run over one million synthetic rows gives the same answers as checking every row again.

## [0.8.0](https://github.com/esdrasrocha/rattleblocks/releases/tag/v0.8.0) · Compose a pipeline

- Start without Git using the [demo ZIP](docs/reproduce.md#from-a-zip). It includes the wheel and its pinned installation command.
- [Build a plan](https://esdrasrocha.github.io/rattleblocks/#builder) with optional document and lookup checks. Compare row counts and integer cents by partition in Python or local PySpark.
- [Review the proof](docs/pipeline.md#what-the-proofs-cover) that the revised join projection agrees with the v0.7.0 definition for all natural count pairs. Existing policy identifiers are unchanged. Record the new build and reevaluate cached decisions when required.
- Run `python examples/pipeline.py` to catch a one-cent shift despite equal batch totals. The wheel adds one catalog entry, `reconcile`, and a final acceptance rule for composed plans.
- The release remains experimental. Rattle checks the specified computations. Python and PySpark collect the inputs to those computations and are tested separately.

## [0.7.0](https://github.com/esdrasrocha/rattleblocks/releases/tag/v0.7.0) · RattleBlocks

- Use `rattleblocks` or `rattleblocks.spark` in new projects. The same wheel provides the earlier `brdocs` imports. The pip distribution and existing business policy IDs retain their original names. Use the [pinned release URL](requirements-demo.txt) to upgrade.
- [Compare mandatory and optional joins](docs/review.md) with `audit_join` and the opt-in `coverage=True` flag. The default Spark schema and `left_join_rows` return values are unchanged. The extended output adds `unmatched_rows` and `coverage_policy`.
- [Stream results](docs/streaming.md) from seven validators. Check the environment with `python -m rattleblocks doctor` and browse with `python -m rattleblocks list`.
- The manifest now names the new Python and PySpark entry points. Code comparing fully qualified names should update those strings. Release 0.7.0 changes software identifiers and the guard executable. Reevaluate old decisions under the new build. [Sample comparisons](tests/compatibility.py) cover 1,260 old fixtures and do not authorize reuse of stored rows.
- The [marketplace](https://esdrasrocha.github.io/rattleblocks/) moved. Update bookmarks and set the Git remote with `git remote set-url origin https://github.com/esdrasrocha/rattleblocks.git` for clones of this repository.

## [0.6.0](https://github.com/esdrasrocha/rattleblocks/releases/tag/v0.6.0) · Experimental

- Add a [left join cardinality contract](docs/join.md), a proof across finite groups, a PySpark adapter and five recorded SQLite comparisons.
- Add a [policy simulation](docs/password-policy.md) using synthetic facts only.
- Ship [generators and replay](docs/reproduce.md) for all twelve components, a pinned demo install, and two additional negative builds.
- Keep the ten previous business policy IDs unchanged. The package version changes the software identifiers. Existing history remains readable. Follow the [reuse guide](docs/pyspark.md) to reevaluate stale builds instead of relabeling stored decisions.

## [0.5.0](https://github.com/esdrasrocha/rattleblocks/releases/tag/v0.5.0)

The first ten-component marketplace with Brazilian and global profiles, synthetic bank screening and integer allocation. The [prior manifest](https://github.com/esdrasrocha/rattleblocks/blob/v0.5.0/python/brdocs/catalog.json) remains available.
