# RattleBlocks v0.8.0 · Self-review of the ZIP release

[Start with the demo ZIP](reproduce.md#from-a-zip) · [Repeat the checks](reproduce.md) · [Selected test output](../benchmarks/v0.8.0/audit.txt) · [Raw measurements](../benchmarks/v0.8.0)

This is the project's own review, written on the release date. No outside party took part.

**Verdict · December 20, 2026.** Ready for a hands-on research demo on the tested Linux platform. Production readiness remains unestablished. Both installation paths passed. One optional Spark load test lost its Java connection on the first attempt. The repeat completed all twelve measurements.

The strongest demonstration takes two rows. Move a cent from Monday to Tuesday. The batch still totals R$230. The [pipeline](extra/pipeline.md) flags both days and accepts the corrected delivery. Then try replacing 1 and 4 cents with 2 and 3 cents **within the same day**. The current check accepts that change. This is the most important missing guarantee for a data team that needs transaction-level reconciliation.

## What a new user actually gets

The review used public downloads for [v0.8.0](https://github.com/esdrasrocha/rattleblocks/releases/tag/v0.8.0), commit [0f30dca](https://github.com/esdrasrocha/rattleblocks/commit/0f30dca). All three archives passed ZIP integrity checks. Five release assets matched [SHA256SUMS](../benchmarks/v0.8.0/SHA256SUMS). The GitHub-generated source ZIP is separate from that manifest. Its extracted project files matched the demo, which adds the Linux wheel and offline requirements.

| Test | Observed result |
| --- | --- |
| Demo ZIP · 637,979 bytes | Fresh virtual environment, no Git checkout, no pip index or cache. [Nine steps passed](../benchmarks/v0.8.0/archive.json), including a path with spaces. The [installer test](../tests/archive.py) refused a different digest before extraction. |
| Source ZIP | Second fresh environment. The pinned wheel downloaded successfully. Both installs passed `pip check` and loaded the package from their own environments. |
| Fixtures ZIP | Replayed all 1,365 rows against both installations. This download contains data and expected answers only. |
| Core suite | Each installation matched 105 and then 2,500 inputs per rule across 13 rules. The larger pass covers 32,500 outputs per installation. Both matched an additional 10,000 generated CNPJs using seed 42. |
| [Join](../tests/guards.py) and [delivery](../tests/pipeline_test.py) | Ten displayed SQLite cases, 256 generated join batches and 100 reconciliation trials passed. The suite also checked 64 boundary summaries and 243 combinations of decision inputs. |
| Compatibility | [1,260 earlier fixtures](../tests/compatibility.py) retained their v0.6.0 policy IDs, hashes and results. The [v0.7.0 projection proof](extra/pipeline.md#what-the-proofs-cover) establishes equality of one join expression for all natural count pairs. Other APIs need separate review. |
| Local PySpark | The demo environment passed the optional suite at 2,500 rows per rule, including two local threads, Parquet snapshots, 16 reuse cases and matching Python and Spark delivery reports. Two stored results were reused and two recomputed. |
| Browser and guides | Checked Chromium at desktop and 375 px widths. All 13 card examples and eight builder variants executed against the sample. [Updated guide checks](../tests/guides.py) passed 10 Python blocks, 19 including Spark. |
| Native tools | [Native tests](verification.md) passed 4,389 CPF and 4,638 CNPJ cases. All 105 ticket size/hit pairs agreed with enumeration of 813,960 subsets. All five executable digests matched the release. |
| Deliberate defects | The verifier rejected all [20 mutations](../tests/negative.sh) with the expected diagnostics. Both [generated templates](catalog.md#design-a-new-component) passed their examples and rejected inverted decisions. |

**Scope of the rebuild.** The extracted source used the existing pinned community compiler, build cache and precomputed upstream proof results. This review did not bootstrap a second compiler or repeat the entire upstream proof chain. The optional Spark dependencies came from a separate local wheel cache. The demo ZIP only contains the core package.

## Local Spark replay

The first attempt completed preflight checks and four warm-ups. The Java gateway stopped responding during the first timed query while other workloads were active. The log shows `Py4JNetworkError` followed by `ConnectionRefusedError`. The cause remains unknown. The repeat ran after the other Spark suites finished. All twelve row counts matched and all twelve disagreement counts were zero. Run large jobs one at a time.

| CPF and CNPJ rows | Spark SQL | Python UDF | pandas UDF | Rattle via Spark |
| ---: | ---: | ---: | ---: | ---: |
| 1 million | 4.64 s | 2.08 s | 1.75 s | 1.53 s |
| 10 million | 9.59 s | 10.84 s | 9.12 s | 5.13 s |
| 100 million | 75.77 s | 85.30 s | 66.99 s | 41.07 s |

[Runner](../benchmarks/pipeline.py) · [Samples](../benchmarks/v0.8.0/pipeline.json) · [Commands](../benchmarks/pipeline.md#reproduce)

One timed action per cell. The runner repeats a pool of 5,000 positions per document kind, with 12 partitions per kind and Arrow batches of 10,000. This measures document validation with a generated range, broadcast join and result check. The full delivery plan, external storage and a distributed cluster remain unmeasured at this scale.

The shared host exposed nine CPUs on AMD EPYC 9V74, Linux x86-64 with AVX2. The load test used Spark 4.0.1 in `local[6]`, Java 21.0.13.1, Python 3.12.16, pandas 2.2.3 and PyArrow 18.1.0. The results support a local observation. One trial cannot establish a general speed advantage.

## Where performance changed

| Experiment | Observation and interpretation |
| --- | --- |
| [Bank screening](extra/banking.md) | 100 million distinct synthetic CPF bases, eight repeating scenarios and zero mismatches. The native stream took 152.565 s versus 123.504 s previously. This includes generation and checking. There were no real customers or registry calls. |
| [Mega-Sena](extra/mega.md) | 1.05 million tickets took a median 1.634 s versus 0.993 s previously. The repeated pool contains 10,500 entries. These timings cannot explain official draw delays. |
| [Python adapter](../benchmarks/v0.8.0/compare.json) | A single CPF took 0.0084 ms in Python and 0.4375 ms via Rattle. For 100,000 CPFs the medians were 421.20 ms and 185.86 ms respectively. For 100,000 CNPJs they were 439.20 ms and 271.63 ms. Batch the calls. |
| [Standalone executables](../benchmarks/v0.8.0/native.json) | C was fastest here. For 100,000 CPFs, C took 26.23 ms, Rattle 101.52 ms and CPython 576.56 ms. This comparison includes process I/O and uses a separate harness. |
| [PostgreSQL and HTTP](../benchmarks/v0.8.0/boundaries.json) | For 2,000 synthetic records, increasing the batch from 1 to 1,000 cut median elapsed time from 429 to 42 ms for the procedure and from 764 to 11 ms for the local API. Both used local connections. |
| [Python libraries](../benchmarks/v0.8.0/libraries.json) | The adapter, validate-docbr, pycpfcnpj and python-stdnum agreed on the 100,000-row sample in pandas and local Spark. Other input formats may differ. |
| [Streaming](streaming.md) | At two million rows, consuming and discarding decisions lowered median peak Python memory from 31.8 to 16.9 MiB. Child processes were excluded. |

## Changes made after the test

The first revision added a five-command ZIP guide, missing Spark inputs and two test scripts for the archive and documentation. The current [README](../README.md) and [demo](https://esdrasrocha.github.io/rattleblocks/#documents) focus on CPF and CNPJ. The tagged downloads retain their original documentation and checksums. The [offline installation](reproduce.md#from-a-zip) and [pipeline experiment](extra/pipeline.md) are still available.

## What still needs work

1. **Protect against hidden changes.** Compare stable transaction keys and values, including duplicates, refunds and deletions. Require the same-day counterexample to fail under the new policy. Keep the current aggregate policy separately versioned.
2. **Repeat on an independent machine.** Automate a clean release installation and rebuild on another compatible host. Investigate JVM termination with resource measurements and retain failed runs. Linux x86-64 and AVX2 remain significant adoption barriers.
3. **Measure the whole job.** Repeat each method with controlled resources, realistic key diversity, skew, storage and end-to-end output checks. Report distributions before recommending a deployment strategy.

The catalog contains first-party experiments. Contracts apply to specified calculations on supplied inputs. Python, grouping, reference data, storage and business interpretation require their own evidence. No official validation with Receita Federal, Banco Central or CAIXA took place. No outside organization has certified this experiment.
