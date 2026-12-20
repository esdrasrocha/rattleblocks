# Follow one CPF through Rattle

Take `100.000.987-44` from [the sample file](../examples/cpf.txt). Run `./lab run` from the repository root to see both verdicts. Here is what happens inside the program.

| Step | Read this code | What to look for |
| --- | --- | --- |
| 1. Read | [CLI](cli/src/main.rt) | The executable sends one line at a time to `cpf_verdict`. |
| 2. Parse | [Document types](documents/src/lib.rt#L131-L137) | `Cpf::parse` trims the input. The parser checks the mask, digits and repetition rule. |
| 3. Calculate | [Arithmetic](digits/src/lib.rt) | The nine digits give weighted sums of 84 and 117, including the first check digit in the second sum. Both leave remainder 7 modulo 11, so both check digits are 4. |
| 4. Reuse | [Typed demo](cli/src/main.rt#L6-L29) | Once parsed, the value can be passed to `register_person(&person)`. Sending text instead causes a type error. |

## Read the contract

```rattle
pub fn parse(text: &str) -> Option<Cpf>
    ensures parsed { specs.Parsed specs.parseCpf text.now result }
{
    let clean = text.trim_ascii();
    Self::parse_clean(clean.as_bytes())
}
```

`ensures` connects the returned value to the [written parsing rule](documents/specs/Lib.antt). A successful parse carries a checked value. A failed parse returns `None`. Compare the [document proofs](documents/proofs/Lib.antt) with the [arithmetic specification](digits/specs/Lib.antt). For CNPJ, the fifth weight wraps from 9 to 2 in the second row.

[Build and deliberately break the rule](../docs/verification.md) · [Other Rattle packages](extra/) · [Catalog](../docs/catalog.md)
