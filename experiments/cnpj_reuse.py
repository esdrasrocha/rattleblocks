"""When the CNPJ rule began to accept letters, which stored decisions must be checked again?

A table holds decisions made under the digits-only rule. The rule now accepts
letters in the first twelve positions. Three ways to bring the table up to date:

  full          check every row again with the new rule
  same build    keep a row only if the same executable decided it (today's can_reuse)
  certificate   check again only the rows whose text contains a letter

The certificate is the theorem in CnpjReuse.antt: without a letter, both rules
give the same answer. This script measures the work each way needs and confirms
that the certificate gives exactly the answers of the full run.

    python experiments/cnpj_reuse.py
    python experiments/cnpj_reuse.py --rows 100000 --letters 0.01
"""
import argparse
import random
import re
from statistics import median
import string
from time import perf_counter

from brdocs import RULES, __version__, validate_many

WEIGHTS = (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
LETTER = re.compile("[A-Za-z]")
OLD_RULE_ID = "experiment/cnpj-digits-only/v1"
NEW_RULE_ID = f"brdocs/{__version__}/cnpj/{RULES['cnpj']['sha256']}"


def check_digit(values):
    rest = sum(v * w for v, w in zip(values, WEIGHTS[-len(values):])) % 11
    return 0 if rest < 2 else 11 - rest


def old_rule(text):
    """The CNPJ rule before letters: 14 digits, bare or masked, two check digits."""
    b = text.encode("utf-8").strip(b" \t\n\x0c\r")
    if len(b) == 18 and b[2] == 46 and b[6] == 46 and b[10] == 47 and b[15] == 45:
        b = b[:2] + b[3:6] + b[7:10] + b[11:15] + b[16:]
    elif len(b) != 14:
        return False
    if any(c < 48 or c > 57 for c in b) or len(set(b)) == 1:
        return False
    v = [c - 48 for c in b]
    return v[12] == check_digit(v[:12]) and v[13] == check_digit(v[:13])


def sample(rng, letters):
    """One synthetic text. Most are well formed. Some carry a wrong digit or a damaged shape."""
    alphabet = string.digits + (string.ascii_uppercase if rng.random() < letters else "")
    base = [rng.choice(alphabet) for _ in range(12)]
    v = [ord(c) - 48 for c in base]
    v.append(check_digit(v))
    v.append(check_digit(v))
    text = "".join(base) + f"{v[12]}{v[13]}"
    kind = rng.random()
    if kind < 0.15:  # wrong last digit
        text = text[:-1] + str((v[13] + 1) % 10)
    if rng.random() < 0.3:
        text = f"{text[:2]}.{text[2:5]}.{text[5:8]}/{text[8:12]}-{text[12:]}"
    if rng.random() < 0.1:
        text = text.lower()
    if rng.random() < 0.05:
        text = rng.choice([" ", "\t", "  "]) + text + rng.choice(["", " ", "\x0c"])
    if 0.15 <= kind < 0.20:  # damaged shape
        text = rng.choice([text[1:], text + "0", text.replace("/", "-"), "\x0b" + text, text[:5] + "@" + text[6:], ""])
    return text


def timed(action, repeats):
    seconds, result = [], None
    for _ in range(repeats):
        start = perf_counter()
        result = action()
        seconds.append(perf_counter() - start)
    return result, median(seconds)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rows", type=int, default=1_000_000)
    parser.add_argument("--letters", type=float, default=0.10, help="Share of rows drawn with letters in the base")
    parser.add_argument("--repeats", type=int, default=5, help="Timed runs per strategy; the median is reported")
    parser.add_argument("--seed", type=int, default=20261220)
    args = parser.parse_args()
    if args.rows < 1 or not 0 <= args.letters <= 1 or args.repeats < 1 or not __debug__:
        parser.error("Use a positive row count, a share between 0 and 1 and Python without -O")

    rng = random.Random(args.seed)
    texts = [sample(rng, args.letters) for _ in range(args.rows)]
    # The stored table: each text with the decision and the rule that made it.
    stored = [(old_rule(text), OLD_RULE_ID) for text in texts]

    def full():
        return validate_many("cnpj", texts), len(texts)

    def same_build():
        again = [i for i, (_, rule) in enumerate(stored) if rule != NEW_RULE_ID]
        fresh = validate_many("cnpj", [texts[i] for i in again])
        result = [decision for decision, _ in stored]
        for i, decision in zip(again, fresh):
            result[i] = decision
        return result, len(again)

    def certificate():
        again = [i for i, text in enumerate(texts) if LETTER.search(text)]
        fresh = validate_many("cnpj", [texts[i] for i in again])
        result = [decision for decision, _ in stored]
        for i, decision in zip(again, fresh):
            result[i] = decision
        return result, len(again)

    (reference, _), _ = timed(full, 1)
    changed = sum(old != new for (old, _), new in zip(stored, reference))
    print(f"{args.rows:,} synthetic rows · {changed:,} decisions differ between the old and the new rule")
    print(f"{'strategy':<12} {'rows checked again':>19} {'share':>7} {'median time':>12}  same answers as full")
    failed = False
    for name, action in (("full", full), ("same build", same_build), ("certificate", certificate)):
        (result, again), seconds = timed(action, args.repeats)
        different = sum(a != b for a, b in zip(result, reference))
        failed |= different > 0
        print(f"{name:<12} {again:>19,} {again / args.rows:>7.1%} {seconds:>10.2f} s  "
              f"{'yes' if not different else f'NO · {different:,} rows differ'}")
    if failed:
        raise SystemExit("A strategy disagreed with the full run")


if __name__ == "__main__":
    main()
