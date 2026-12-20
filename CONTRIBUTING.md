# Build a reusable validation component

**A small contribution is enough.** [Describe a rule or submit a counterexample](https://github.com/esdrasrocha/rattleblocks/issues/new/choose) with the expected answer. Try the [synthetic data generator](docs/reproduce.md) without a compiler. A useful first review is to find a case the specification missed.

## Check the reader experience

Run [the archive and guide checks](docs/reproduce.md#5-repeat-the-installation-audit) for changes to installation instructions or examples. For a new release, review and store its asset digests before running the archive test. Keep published archives unchanged. For a correction, link the updated guide from the release notes.

## Implement a rule

Start by reading [the CPF constructor](rattle/documents/src/lib.rt), its [specification](rattle/documents/specs/Lib.antt) and the [proofs](rattle/documents/proofs/Lib.antt). Anyone can reproduce the project with the compiler and test tools alone.

1. **Define the rule.** Link a primary source and pin its revision. Describe valid and invalid inputs, leading zeros, alphabet, masking and rules beyond a checksum. Include public examples or synthetic values only.
2. **Specify the decision in AnTT.** Cover acceptance and rejection. A rule that only says every accepted value is valid could allow rejecting everything.
3. **Implement a total Rattle constructor.** Give the type private fields and a validity invariant. Expose a read-only view whose contract lets a consumer reuse the property.
4. **Prove composition.** If a formatter exists, show that parsing the canonical representation recovers the original model. Keep external I/O separate. A file, Python value or Parquet row has a different trust boundary.
5. **Try to break it.** Reverse a comparison in a temporary copy, then require a failure for the expected proof obligation. Keep specifications fixed. Avoid proof bypasses or extra assumptions.
6. **Test the boundaries.** Add independent fixtures, invalid characters, null handling and batch alignment. Document which claims are proven, tested or out of scope.

Run these checks after [setup](docs/verification.md#rebuild-and-check-the-proofs).

```bash
./lab test
./lab negative
export PYTHONPATH="$PWD/python"
python tests/contracts.py
python tests/python_adapter.py
python benchmarks/native.py --rows 1000 --repeats 2
```

For changes to the Spark adapter, also run [the local integration test](docs/pyspark.md#reproduce-locally). For performance claims include hardware, versions, raw timings, input generation and an output equality check. Never attach production IDs or private logs to an issue.

## Add a catalog entry

Use English for public docs and synthetic examples. Provide a stable rule ID and region, a versioned source, accepted types, independent oracle, negative build, artifact SHA-256, trust assumptions and a runnable batch example. Increment the policy version when decisions or accepted inputs change, including reference snapshots. Keep earlier release manifests accessible.

Update the [manifest](python/brdocs/catalog.json), [catalog](docs/catalog.md), Python and Spark entry points and [examples](examples/cases.py). Add a card and example in [the catalog page](docs/index.html), run `python3 tools/sync_market.py` and test the page offline. Include expected outputs in [the generator](tools/fixtures.py) and replay the batch. If a Spark adapter would be inappropriate, explain the reason in the guide and set its manifest value to `null`. Pin the wheel digest in the page and `requirements-demo.txt`, and the `brcheck` digest in `tools/get-brcheck.sh`. See the [roadmap](docs/roadmap.md).

## Build the Python package

Use `./lab build` to compile all five executables. For local development, run `export PYTHONPATH="$PWD/python"` from the repository root. The source adapter locates `out/brcheck`. For Spark, pass a reviewed executable path and digest when they differ from the release.

The release builder [tools/linux_wheel.py](tools/linux_wheel.py) takes the pinned upstream Git checkout root as its argument. Run it with Python, pip, setuptools 77+ and wheel installed. It checks native digests, adds five executables and upstream notices, then writes a platform wheel under `dist/`. An ordinary `pip wheel .` builds only the Python wrapper.
