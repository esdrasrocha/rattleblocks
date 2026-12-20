"""Synthetic integration cases. No registry calls or customer data."""
import itertools
from pathlib import Path
import random
import unittest

from brdocs import validate_many
from brdocs.bank import assess_many


def invoice(issuer="11222333000181", month="12", model="55", uf="41"):
    base = uf + "26" + month + issuer + model + "001000000123112345678"
    assert len(base) == 43
    total = sum((ord(c) - 48) * (2 + i % 8) for i, c in enumerate(reversed(base)))
    return base + str((10 * total % 11) % 10)


def file_rows(groups=(2, 1)):
    def record(batch, kind, counts=""):
        return (f"104{batch:04d}{kind}" + " " * 9 + counts).ljust(240)
    records = [record(0, 0)]
    for i, size in enumerate(groups, 1):
        records += [record(i, 1)] + [record(i, 3)] * size + [record(i, 5, f"{size+2:06d}")]
    return records + [record(9999, 9, f"{len(groups):06d}{len(records)+1:06d}")]


class Rules(unittest.TestCase):
    def test_invoice(self):
        alpha = invoice("12ABC34501DE35")
        good = [invoice(), alpha, invoice(month="01"), invoice(uf="53")]
        bad = [invoice("11222333000182"), invoice("12ABC34501DE36"), invoice(month="00"),
               invoice(month="13"), invoice(model="65"), invoice(uf="99"), alpha.lower(),
               alpha[1:], alpha + "1", "１" * 44]
        for valid in good:
            bad.extend(valid[:-1] + d for d in "0123456789" if d != valid[-1])
        self.assertEqual(validate_many("nfe", good + bad), [True]*len(good) + [False]*len(bad))

    def test_city(self):
        ids = Path(__file__).resolve().parents[1].joinpath("python/brdocs/municipalities.txt").read_text().splitlines()
        self.assertEqual(len(ids), 5571)
        self.assertEqual(sorted(set(ids)), ids)
        self.assertTrue(all(validate_many("ibge", ids)))
        self.assertFalse(any(validate_many("ibge", ["99:" + v for v in ids])))
        self.assertEqual(validate_many("ibge", ["41:4106902", "42:4106902", "4100000", None]),
                         [True, False, False, None])

    def test_file(self):
        rows = file_rows()
        good = "".join(rows)
        bad = [good[:-1], good[240:], good[:-240], good.replace("104", "001", 1),
               good.replace("000002000009", "000001000009"),
               good.replace("000002000009", "000002000008"),
               good.replace("000004 ", "000003 ", 1),
               "".join(rows[:1] + rows[2:4] + rows[1:2] + rows[4:]),
               "".join(file_rows((0,))), "x" * 240, good + "\n" + good]
        self.assertNotIn(good, bad)
        self.assertEqual(validate_many("cnab240", [good] + bad), [True]+[False]*len(bad))

    def test_products(self):
        rng = random.Random(20261220)
        items = []
        for length in (8, 12, 13, 14):
            for _ in range(250):
                base = "".join(str(rng.randrange(10)) for _ in range(length - 1))
                check = -sum(int(x) * (3 if i % 2 == 0 else 1)
                             for i, x in enumerate(reversed(base))) % 10
                items += [base + str(check), base + str((check + 1) % 10)]
        self.assertEqual(validate_many("gtin", items), [True, False] * 1000)
        self.assertEqual(validate_many("isbn13", ["9780306406157","4006381333931",
                         "9780306406158", "978-0-306-40615-7", "9790000000001"]),
                         [True, False, False, False, True])

    def test_bank(self):
        rows, masks = [], []
        for cpf, named, ref, equal, city, income in itertools.product([True, False], repeat=6):
            rows.append(("10000098744" if cpf else "10000098745", "Demo" if named else None,
                         ("Demo" if equal else "Demo Extra") if ref else "",
                         "41:4106902" if city else "42:4106902", income))
            masks.append((not cpf) + 2*(not named) + 4*(not ref) + 8*(named and ref and not equal)
                         + 16*(not city) + 32*(not income))
        self.assertEqual(assess_many(rows, batch_size=9), masks)
        self.assertEqual(assess_many([None, ("x", "|", "", "", True), rows[0]]), [64, 64, 0])


if __name__ == "__main__":
    unittest.main()
