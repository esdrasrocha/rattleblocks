"""Generate deterministic CPF and CNPJ fixtures without Rattle, then replay them against the package."""
import argparse
import hashlib
from itertools import islice
import json
from pathlib import Path
import random
import string

ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / "python/brdocs/catalog.json").read_bytes())
RULES = CATALOG["rules"]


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


def sample(key, i, rng):
    bad = i % 2
    if key in ("cpf", "cnpj"):
        value = document(rng, key == "cnpj")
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
                line = (json.dumps(data, separators=(",", ":")) + "\n").encode()
                output.write(line)
                digest.update(line)
        meta["files"][key] = dict(sha256=digest.hexdigest(), policy=RULES[key]["policy"])
    (path / "manifest.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Generated {len(keys) * rows:,} rows in {path}")


def evaluate(key, rows):
    from brdocs import validate_many
    return validate_many(key, [r["input"] for r in rows])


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
