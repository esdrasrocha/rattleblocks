"""Black-box differential tests against a separately written right-to-left oracle."""
from pathlib import Path
import random
import string
import subprocess
import sys

RNG = random.Random(20261220)
N = 1_000


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def digit(base, kind):
    # Brazilian weights start at the right edge. Only CNPJ wraps after 9.
    total = 0
    for i, c in enumerate(reversed(base)):
        weight = 2 + (i if kind == 'cpf' else i % 8)
        total += (ord(c) - 48) * weight
    return str((10 * total % 11) % 10)


def mask(kind, s):
    if kind == 'cpf':
        return f'{s[:3]}.{s[3:6]}.{s[6:9]}-{s[9:]}'
    return f'{s[:2]}.{s[2:5]}.{s[5:8]}/{s[8:12]}-{s[12:]}'


def boundaries(kind):
    # Exhaust every possible two-digit suffix for these known examples.
    samples = (['10000098744', '01234567890'] if kind == 'cpf'
               else ['12ABC34501DE35', '11222333000181', '60602224000103'])
    for sample in samples:
        for pair in range(100):
            candidate = f'{sample[:-2]}{pair:02d}'
            yield candidate, candidate == sample
        formatted = mask(kind, sample)
        yield '\t' + formatted.lower() + '\f ', True
        for i, c in enumerate(formatted):
            if c in './-':
                yield formatted[:i] + ':' + formatted[i + 1:], False
        # Bad bytes on the boundaries of the three legal ASCII ranges.
        for c in '/:@[`{\x00':
            for i in range(len(sample)):
                yield sample[:i] + c + sample[i + 1:], False


def cases(kind):
    yield from boundaries(kind)
    if kind == 'cpf':
        yield '100.000.987-44', True
        yield '10000098745', False
        yield '01234567890', True
        yield '  012.345.678-90  ', True
        yield '100.000987-44', False
        yield '100-000.987.44', False
        yield '1000009874A', False
        yield '1000009874４', False
        yield '10000098744!', False
        yield '12ABC34501DE35', False
    else:
        yield '12.ABC.345/01DE-35', True
        yield '12abc34501de35', True
        yield '12.ABC.345/01DE-36', False
        yield '12.ABC.345-01DE/35', False
        yield '12.ABC.345/01DE-3Z', False
        yield '12.ABC.345/01DE-AA', False
        yield '12@BC34501DE35', False
        # Check digits are decimal. With A=17 … Z=42, '1I' and '0S' both add up to 35.
        yield '12ABC34501DE1I', False
        yield '12ABC34501DE0S', False
        # '@' sits just below 'A'. A parser that admitted it would compute 63.
        yield '12@BC34501DE63', False
        yield '11.222.333/0001-81', True
        yield '11222333000182', False
        # A fifth-position rollover witness for the wrong-weight mutation.
        yield '00083000000011', True
        yield '00083000000019', False
        yield '10000098744', False
    for c in string.digits:
        yield c * (11 if kind == 'cpf' else 14), False
    for s in ('', ' ', '0', 'abc', '🚲', 'NaN', '9' * 10000):
        yield s, False
    for i in range(N):
        alphabet = string.digits
        if kind == 'cnpj' and i % 2:
            alphabet += string.ascii_uppercase
        base = ''.join(RNG.choice(alphabet) for _ in range(9 if kind == 'cpf' else 12))
        part = base + digit(base, kind)
        s = part + digit(part, kind)
        check(len(set(s)) > 1, 'test generator produced a repeated sequence')
        yield s, True
        yield mask(kind, s.lower()), True
        yield s[:-2] + str((int(s[-2]) + 1) % 10) + s[-1], False
        yield s[:-1] + str((int(s[-1]) + 1) % 10), False


def run(*args, data='', expected=0):
    p = subprocess.run([BINARY, *args], input=data, text=True,
                       capture_output=True, timeout=60)
    check(p.returncode == expected, f'{args}: exit {p.returncode}, stderr={p.stderr!r}')
    return p.stdout.splitlines()


def main():
    for mode in ('cpf', 'cnpj'):
        vectors = list(cases(mode))
        rows = run(mode, data=''.join(s + '\n' for s, _ in vectors))
        check(len(rows) == len(vectors), f'{mode}: expected {len(vectors)} rows, got {len(rows)}')
        for i, (actual, (s, valid)) in enumerate(zip(rows, vectors)):
            expected = 'VALID' if valid else 'INVALID'
            check(actual == expected, f'{mode} fixture {i}, {s[:32]!r}: {actual!r} != {expected}')
        print(f'{mode.upper()}: {len(rows)} cases passed')
    check(run('cpf', data='10000098744\r\n01234567890') == ['VALID', 'VALID'],
          'CRLF and final line without newline')
    check(run('cnpj') == [], 'empty stream')
    check(run('demo') == [
        'CPF view: 100.000.987-44',
        'Original typed value: PERSON_ACCEPTED',
        'After revalidation: PERSON_ACCEPTED',
        'CNPJ view: 12.ABC.345/01DE-35',
        'Original typed value: BUSINESS_ACCEPTED',
        'Changed check digit: REJECTED',
    ], 'unexpected typed composition demo')
    run(expected=2)
    run('unknown', expected=2)
    print('Streaming, typed composition and usage checks passed')


if __name__ == '__main__':
    BINARY = Path(sys.argv[1]).resolve()
    main()
