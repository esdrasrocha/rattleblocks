# Component catalog

[Quick start](../README.md#run-it-from-a-clone) · [Test report](release-review.md)

Use [one versioned wheel](../README.md#run-it-from-a-clone) for all thirteen first-party components. [Browse the manifest](../python/brdocs/catalog.json) or call `rattleblocks.catalog()` to inspect policy IDs, SHA-256 digests, proof scope, source contracts and test paths. This is an independent, curated prototype. It has no automated third-party installs. The README shows [where each contract starts](../README.md#what-is-proved-and-what-is-only-tested): at the input text for `cpf` and `cnpj`, at already parsed values or supplied counts for the others. Two entries, `mega_sena` and `password_policy`, are demonstrations outside data engineering.

Run `python -m rattleblocks list` for the installed policy IDs. Run `python examples/cases.py` from a clone or the extracted ZIP for one example per rule.

## Brazil

These seven profiles target Brazilian identifiers, domestic institutions and local rules. Their algorithms may also be useful elsewhere. The policies themselves have a Brazilian scope.

| Key | Accepted input | What is checked |
| --- | --- | --- |
| `cpf` | `100.000.987-44` | Nine decimal digits, two check digits, mask and repetition rules |
| `cnpj` | `12.ABC.345/01DE-35` | Twelve ASCII letters or digits and two decimal check digits. Numeric CNPJ also works. |
| `nfe` | `41261212ABC34501DE35550010000001231123456789` | Compact 44-character model 55 key, UF, month, numeric or uppercase alphanumeric CNPJ issuer and check digit |
| `ibge` | `4106902` or `41:4106902` | Code lookup in the pinned snapshot and, when supplied, consistency with the two-digit UF |
| `cnab240` | Concatenated 240-byte records | CAIXA SIGCB file envelope and counts, under the limited profile below |
| [`bank_pf`](banking.md) | Five fields after a trusted reference join | CPF, name, location and income evidence flags |
| [`mega_sena`](mega.md) | Ticket arrays and a supplied draw | Validity, hits and winning subset counts |

**Identifier scope.** Keep strings and leading zeros. CPF and CNPJ accept compact and fully masked forms. See [normalization and formula sources](verification.md#check-a-file-or-a-single-value). No real identity or registration has been checked with Receita Federal.

**NF-e.** The [official layout](https://moc.sped.fazenda.pr.gov.br/NFe_NFCe/VisaoGeral.html) and [NT 2026.004](https://www.nfe.fazenda.gov.br/PORTAL/exibirArquivo.aspx?AspxAutoDetectCookieSupport=1&conteudo=2%2FTP%2FAP+Pb4%3D) inform the profile. The CLI admits uppercase letters only inside the first twelve issuer positions. It passes the parsed CNPJ to the verified decision function. The issuer must match the values in the key. CPF issuers, series eligibility, permitted emission modes, XML, digital signatures and SEFAZ authorization are outside scope.

**IBGE.** [Municipality table](https://www.ibge.gov.br/explica/codigos-dos-municipios.php) · [Source API](https://servicodados.ibge.gov.br/api/v1/localidades/municipios?orderBy=id) · [Pinned IDs](../python/brdocs/municipalities.txt). On 2026-12-20 we extracted only the 5,571 numeric IDs returned by IBGE, sorted ascending, one per line with LF endings. The date identifies the retrieval, not legal validity in a historical year. Check the digest in the manifest. An update requires a fresh snapshot, review and policy version. The adapter authenticates the bytes relative to the manifest. The CLI checks order and count and uses binary search. The verified predicate checks the candidate and UF. Lookup integration was tested against every included ID and every mismatched test UF.

**CNAB 240.** The [CAIXA SIGCB collection manual](https://www.caixa.gov.br/Downloads/cobranca-caixa/Manual_de_Leiaute_de_Arquivo_Eletronico_CNAB_240.pdf#page=37) describes the trailer. Supply one ASCII file per string with line separators removed after validating individual record lengths. Keep spaces intact. Bank 104, file types 0 and 9, lots of type 1, one or more detail records of type 3 per lot and trailers of type 5 are supported. Lot counts include header and trailer. File trailer positions 18–23 contain lots and 24–29 contain records. Only the aggregate count identity has a formal contract. Offset parsing and ordering are integration-tested. Fields unrelated to counts, financial reconciliation, segment semantics and other banks are out of scope. Use small batches for large files.

## Global

| Key | Example | Scope |
| --- | --- | --- |
| `gtin` | `4006381333931` | Compact GTIN-8, GTIN-12, GTIN-13 or GTIN-14 aligned to fourteen digits |
| `isbn13` | `9780306406157` | Compact thirteen-digit ISBN prefix 978/979 and shared checksum |
| [`allocation`](finance.md) | `(10000, 0, 3)` | Exact integer allocation with residual for principal or depreciation |
| [`reconcile`](pipeline.md) | `(1, 15000, 1, 14999)` | Compare signed cents and row counts for each partition. [Compose a plan](https://esdrasrocha.github.io/rattleblocks/#builder). |
| [`left_join`](join.md) | `(2, 2)` | Project output and missing matches. [Compare two contracts](review.md) for a customer lookup. |
| [`password_policy`](password-policy.md) | `(15, False, Blocklist.CLEAR)` | Decision from a synthetic length, MFA context and blocklist status. Python only. |

[GS1 specifications](https://www.gs1.org/docs/barcodes/GS1_General_Specifications.pdf) and the [International ISBN Agency](https://www.isbn-international.org/content/what-isbn/10) describe the formats. These checks cover digit patterns and arithmetic only. They do not prove assignment, publisher ranges or product existence.

## Use a component

```python
from rattleblocks import validate_many

assert validate_many("gtin", ["4006381333931", "4006381333932"]) == [True, False]
```

The seven string validators use `validate_many` in Python and `add_validation` in PySpark. Nulls stay null. The six structured components have dedicated Python entry points. All except the synthetic password policy have Spark adapters. See [all thirteen working examples](../examples/cases.py), [Spark integration tests](../tests/spark_local.py) and [future cases](roadmap.md).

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
