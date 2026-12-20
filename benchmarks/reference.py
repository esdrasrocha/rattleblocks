"""Standalone CPython baseline. No Spark, Rattle or third-party imports."""
from operator import mul
import re
import sys

WEIGHTS = {
    "cpf": ((10, 9, 8, 7, 6, 5, 4, 3, 2), (11, 10, 9, 8, 7, 6, 5, 4, 3)),
    "cnpj": ((5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2),
             (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3)),
}
PATTERNS = {
    "cpf": re.compile(r"[0-9]{11}|[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}"),
    "cnpj": re.compile(r"[A-Z0-9]{12}[0-9]{2}|[A-Z0-9]{2}\.[A-Z0-9]{3}\.[A-Z0-9]{3}/[A-Z0-9]{4}-[0-9]{2}"),
}
STRIP_MASK = str.maketrans("", "", "./-")


def python_check(kind, text):
    """Ordinary Python functions, precompiled masks and fixed weight rows."""
    if text is None:
        return None
    if "\n" in text or "\r" in text or not text.isascii():
        return False
    text = text.strip(" \t\f").upper()
    if not PATTERNS[kind].fullmatch(text):
        return False
    digits = text.translate(STRIP_MASK) if "." in text else text
    if digits.count(digits[0]) == len(digits):
        return False
    raw = [c - 48 for c in digits.encode("ascii")]
    first, second = WEIGHTS[kind]
    d1 = (10 * sum(map(mul, raw, first)) % 11) % 10
    d2 = (10 * (sum(map(mul, raw, second)) + 2 * d1) % 11) % 10
    return raw[-2] == d1 and raw[-1] == d2


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in WEIGHTS:
        sys.exit(2)
    kind = sys.argv[1]
    for line in sys.stdin.buffer:
        text = line.decode("utf-8").strip(" \t\r\n\f")
        sys.stdout.write("VALID\n" if python_check(kind, text) else "INVALID\n")
