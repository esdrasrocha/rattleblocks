"""Generate deterministic JSONL fixtures without Rattle, then replay them against a wheel."""
import argparse
import hashlib
from itertools import islice
import json
from math import comb
from pathlib import Path
import random
import string

ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / "python/brdocs/catalog.json").read_bytes())
RULES = CATALOG["rules"]
DRAW = [1, 2, 3, 4, 5, 6]


def document(rng, company):
    alphabet = string.digits + (string.ascii_uppercase if company and rng.randrange(2) else "")
    base = "".join(rng.choices(alphabet, k=12 if company else 9))
    if len(set(base)) < 2:
        base = ("1" if base[0] == "0" else "0") + base[1:]
    for _ in range(2):
        total = sum((ord(c) - 48) * (2 + (i % 8 if company else i))
                    for i, c in enumerate(reversed(base)))
        base += str((10 * total % 11) % 10)
    return base


def trailer(rng, bad):
    details = rng.randint(1, 4)

    def line(lot, kind, counts=""):
        return (f"104{lot:04d}{kind}" + " " * 9 + counts).ljust(240)

    return (line(0, 0) + line(1, 1) + line(1, 3) * details
            + line(1, 5, f"{details + 2:06d}")
            + line(9999, 9, f"000001{details + 4 + bad:06d}"))


def sample(key, i, rng):
    bad = i % 2
    if key in ("cpf", "cnpj"):
        value = document(rng, key == "cnpj")
    elif key == "nfe":
        base = "412612" + document(rng, True) + "55001000000123112345678"
        total = sum((ord(c) - 48) * (2 + j % 8) for j, c in enumerate(reversed(base)))
        value = base + str((10 * total % 11) % 10)
    elif key in ("gtin", "isbn13"):
        if key == "isbn13":
            base = rng.choice(["978", "979"]) + "".join(rng.choices(string.digits, k=9))
        else:
            base = "".join(rng.choices(string.digits, k=rng.choice([7, 11, 12, 13])))
        weighted = sum(int(c) * (3 if j % 2 == 0 else 1) for j, c in enumerate(reversed(base)))
        value = base + str(-weighted % 10)
    elif key == "ibge":
        city = rng.choice(["4106902", "3550308", "3304557", "5300108"])
        return ("99" if bad else city[:2]) + ":" + city, not bad
    elif key == "cnab240":
        return trailer(rng, bad), not bad
    elif key == "mega_sena":
        n, hits = 6 + i // 7 % 15, i % 7
        ticket = rng.sample(DRAW, hits) + rng.sample(range(7, 61), n - hits)
        rng.shuffle(ticket)
        return ticket, [True, hits, *(comb(hits, k) * comb(n - hits, 6 - k) for k in (4, 5, 6))]
    elif key == "bank_pf":
        mask = (0, 1, 2, 4, 8, 16, 32, 55)[i % 8]
        cpf = document(rng, False) if not mask & 1 else ""
        name = "" if mask & 2 else "Example Person"
        ref = "" if mask & 4 else ("Example Other" if mask & 8 else "Example Person")
        return [cpf, name, ref, "42:4106902" if mask & 16 else "41:4106902", not mask & 32], mask
    elif key == "allocation":
        opening, n = rng.randint(0, 100000000), rng.randint(1, 360)
        floor = rng.randint(0, opening)
        return [opening, floor, n], [*divmod(opening - floor, n), n, floor]
    elif key == "reconcile":
        n, a = rng.randint(1, 100000), rng.randint(-10**10, 10**10)
        case = i % 4
        return [n, a, n + (case & 1), a - (case >> 1)], case
    elif key == "left_join":
        left, right = rng.randint(0, 20), i % 5
        # Explicitly enumerate the small Cartesian product, including the unmatched row.
        return [left, right], sum(1 for _ in range(left) for _ in (range(right) or [None]))
    elif key == "password_policy":
        n = [7, 8, 14, 15, 16, 64][i % 6]
        mfa = bool((i // 6) % 2)
        status = ("CLEAR", "BLOCKED", "UNAVAILABLE")[(i // 12) % 3]
        return [n, mfa, status], status == "CLEAR" and (n >= 15 or (mfa and n >= 8))
    else:
        raise ValueError("Unknown rule")
    if bad:
        value = value[:-1] + str((int(value[-1]) + 1) % 10)
    return value, not bad


def generate(path, keys, rows, seed):
    if rows < 1:
        raise ValueError("Supply a positive row count")
    path.mkdir(parents=True, exist_ok=False)
    meta = dict(version=CATALOG["package"], seed=seed, rows_per_rule=rows, files={})
    for key in keys:
        rng = random.Random(f"{seed}/{key}")
        digest = hashlib.sha256()
        with (path / f"{key}.jsonl").open("xb") as output:
            for i in range(rows):
                value, expected = sample(key, i, rng)
                data = dict(row=i, input=value, expected=expected)
                if key == "mega_sena":
                    data["draw"] = DRAW
                line = (json.dumps(data, separators=(",", ":")) + "\n").encode()
                output.write(line)
                digest.update(line)
        meta["files"][key] = dict(sha256=digest.hexdigest(), policy=RULES[key]["policy"])
    (path / "manifest.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Generated {len(keys) * rows:,} rows in {path}")


def evaluate(key, rows):
    from brdocs import validate_many
    from brdocs.bank import assess_many
    from brdocs.finance import allocate_many
    from brdocs.guard import Blocklist, left_join_rows, password_policy
    from brdocs.mega import score_many
    inputs = [r["input"] for r in rows]
    if key == "mega_sena":
        if any(r["draw"] != DRAW for r in rows):
            raise ValueError("Unexpected draw")
        return [list(v) for v in score_many(DRAW, inputs)]
    if key == "allocation":
        return [list(v) for v in allocate_many(inputs)]
    if key == "bank_pf":
        return [int(v) for v in assess_many(inputs)]
    if key == "reconcile":
        from rattleblocks import reconcile_many
        return list(map(int, reconcile_many(inputs)))
    if key == "left_join":
        return left_join_rows(inputs)
    if key == "password_policy":
        return password_policy((size, mfa, Blocklist[status]) for size, mfa, status in inputs)
    return validate_many(key, inputs)


def replay(path):
    from brdocs import catalog
    meta = json.loads((path / "manifest.json").read_bytes())
    if (meta["version"] != catalog()["package"] or not meta["files"]
            or not meta["files"].keys() <= RULES.keys() or meta["rows_per_rule"] < 1):
        raise ValueError("Unexpected dataset or package version")
    for key, entry in meta["files"].items():
        if entry["policy"] != catalog()["rules"][key]["policy"]:
            raise ValueError(f"Wrong policy for {key}")
        digest = hashlib.sha256()
        count = 0
        distinct = set()
        with (path / f"{key}.jsonl").open("rb") as src:
            while lines := list(islice(src, 2048)):
                digest.update(b"".join(lines))
                batch = [json.loads(line) for line in lines]
                for item, result in zip(batch, evaluate(key, batch), strict=True):
                    if item["row"] != count or json.dumps(item["expected"]) != json.dumps(result):
                        raise ValueError(f"Mismatch in {key} at row {count}")
                    distinct.add(hashlib.sha256(json.dumps(item["input"]).encode()).digest()[:8])
                    count += 1
        if count != meta["rows_per_rule"] or digest.hexdigest() != entry["sha256"]:
            raise ValueError(f"Changed or incomplete dataset for {key}")
        # Several generators cycle through a few cases, so the row count overstates coverage.
        print(f"{key}: {count:,} matched · {len(distinct):,} distinct inputs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    gen = commands.add_parser("generate")
    gen.add_argument("directory", type=Path)
    gen.add_argument("--rule", choices=sorted(RULES))
    gen.add_argument("--rows", type=int, default=105, help="Rows per rule")
    gen.add_argument("--seed", type=int, default=20261220)
    commands.add_parser("replay").add_argument("directory", type=Path)
    args = parser.parse_args()
    if args.action == "generate":
        generate(args.directory, [args.rule] if args.rule else list(RULES), args.rows, args.seed)
    else:
        replay(args.directory)


if __name__ == "__main__":
    main()
