# A policy decision using synthetic metadata

[CPF and CNPJ](../../README.md) · [Guides](../README.md) · [Catalog](../catalog.md)

**Educational experiment, Python only.** Keep real passwords, credentials, hashes and user records out of this project. The example operates on invented facts. There is no authentication service, password storage, network lookup or Spark adapter.

The question is narrow. If a verifier supplies a length, a usage context and a completed blocklist result, is the decision consistent with one written policy?

Run `python examples/cases.py` for the synthetic policy example alongside the other twelve rules.

## Three facts

1. `size` is a synthetic length in Unicode code points.
2. `mfa_only` means every use of that password requires a second factor. Merely offering optional MFA does not meet this condition.
3. `status` represents the result of checking the full candidate against a blocklist. The simulator supplies this fact directly.

The profile draws on [NIST SP 800-63B-4, section 3.1.1.2](https://pages.nist.gov/800-63-4/sp800-63b.html#passwords). We choose the permitted minimum of eight for MFA-only use and fifteen otherwise. Both require a clear result. Rejecting an unavailable lookup is a local design decision. The example omits character-mix requirements and covers only a subset of the guidance.

```python
from rattleblocks import Blocklist, password_policy

assert password_policy([
    (14, False, Blocklist.CLEAR),
    (15, False, Blocklist.CLEAR),
    (8, True, Blocklist.CLEAR),
    (20, False, Blocklist.BLOCKED),
    (20, True, Blocklist.UNAVAILABLE),
]) == [False, True, True, False, False]
```

## What can be proved?

The [specification](../../rattle/extra/guard/specs/Lib.antt) defines the decision as a clear status **and** a sufficient length. The [Rattle function](../../rattle/extra/guard/src/lib.rt) must return exactly this result. [Tests](../../tests/guards.py) cover 54 combinations, invalid metadata and malformed native replies. A [deliberately altered implementation](../../tests/negative.sh) would accept an unavailable status. The build rejects it.

A pass says nothing about guessability. The function cannot establish that a lookup happened, that the list is current, that length was counted correctly or that MFA is enforced. A real verifier also needs secure secret handling, rate limiting and other controls. Never send secrets to this demo or treat its result as a security certification.
