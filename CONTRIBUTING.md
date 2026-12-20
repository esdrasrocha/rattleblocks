# Build a reusable validation component

Start by reading [the CPF constructor](documents/src/lib.rt), its [specification](documents/specs/Lib.antt) and the [proofs](documents/proofs/Lib.antt). Anyone can reproduce the project with the compiler and test tools alone.

1. **Define the rule.** Link a primary source and pin its revision. Describe valid and invalid inputs, leading zeros, alphabet, masking and rules beyond a checksum. Include public examples or synthetic values only.
2. **Specify the decision in AnTT.** Cover acceptance and rejection. A rule that only says every accepted value is valid could allow rejecting everything.
3. **Implement a total Rattle constructor.** Give the type private fields and a validity invariant. Expose a read-only view whose contract lets a consumer reuse the property.
4. **Prove composition.** If a formatter exists, show that parsing the canonical representation recovers the original model. Keep external I/O separate. A file, Python value or Delta row has a different trust boundary.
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

For changes to the Spark adapter, also run [the local integration test](docs/databricks.md#reproduce-locally). For performance claims include hardware, versions, raw timings, input generation and an output equality check. Never attach production IDs or private logs to an issue.
