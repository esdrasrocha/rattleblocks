# Reusable validation rules

A team can install one [Linux wheel](../README.md#try-it-in-python), choose a rule and use it in many projects. The wheel includes both published rules. No document is sent to a service or checked against a government registry.

| Policy | Data contract | Example that passes | Example that fails |
| --- | --- | --- | --- |
| `brdocs/cpf/v1` | 9 decimal digits + 2 check digits | `100.000.987-44` | `100.000.987-45` |
| `brdocs/cnpj/v1` | 12 ASCII letters or digits + 2 decimal check digits | `12.ABC.345/01DE-35` | `12.ABC.345/01DE-36` |

These are project policy identifiers. They carry no government certification. Both rules accept compact or exactly masked text and reject repeated single-character IDs. Preserve leading zeros. See [accepted forms and formula references](verification.md#check-a-file-or-a-single-value).

## Where to look

| Component | Role |
| --- | --- |
| [digits](../digits/src/lib.rt) | Implements both check-digit calculations against [explicit mathematical weights](../digits/specs/Lib.antt) |
| [documents](../documents/src/lib.rt) | Parses, constructs and formats typed values under [contracts](../documents/specs/Lib.antt) with [proofs](../documents/proofs/Lib.antt) |
| [cli](../cli/src/main.rt) | Provides the native executable and line protocol |
| [brdocs](../python/brdocs) | Batches Python inputs and adds versioned Spark columns |
| [Notebook](../examples/databricks.py) | Shows incremental reuse and an example history |
| [Evidence](verification.md#break-it-on-purpose) | Describes six intentionally broken builds and 9,027 test cases |

A Rattle consumer can pass `&Cpf` to another verified function that requires a CPF. A Spark consumer instead relies on a controlled snapshot and [explicit reuse checks](databricks.md). An altered Boolean cannot be detected by matching version strings alone.

## Design a new component

The optional [project assistant instructions](../skills/rattle-contracts/SKILL.md) describe two templates. The [generator](../skills/rattle-contracts/scripts/generate.py) also works directly with Python 3.10+. No agent installation is required.

| Example | Model | Evidence |
| --- | --- | --- |
| [Payment terms](../examples/contracts/payment_days.json) | Inclusive interval from 1 to 90 days on a u32 | Build and examples passed. Inverted decision failed its proof. |
| [Parcel code](../examples/contracts/parcel_code.json) | Four normalized digits and one modulo-11 digit | Build and examples passed. Inverted decision failed its proof. |

Generate source in a new directory, then inspect it. Generation alone does not check a proof.

```bash
python3 skills/rattle-contracts/scripts/generate.py examples/contracts/payment_days.json --out out/preview
```

After [toolchain setup](verification.md#rebuild-and-check-the-proofs), use a fresh output path for each verification.

```bash
source ./out-env.sh
for name in payment_days parcel_code; do
  python3 skills/rattle-contracts/scripts/generate.py "examples/contracts/$name.json" --out "out/$name-v1" --verify
done
```

Each run emits a build definition, Rattle library, AnTT specification and proof tactic. It tests supplied examples, inverts a decision in a temporary copy and requires the expected proof failure. The examples cover normalized values only. Neither example ships as a Python validator. A shared generator can encode a misunderstanding in both specification and implementation. Review the specification against an independent rule before publishing.

## Toward a marketplace

This is a small repository catalog. The next step is a searchable registry of independently reviewed packages. A listing should identify an owner, rule source, policy version, supported platforms, artifact digest, reproducible proof checks, negative tests and known limitations. Preserve old versions so consumers can replay historical decisions. [Contribution guide](../CONTRIBUTING.md).
