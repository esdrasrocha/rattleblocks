"""Run with python examples/join.py after installing the release wheel."""
from collections import Counter
import sqlite3

from rattleblocks import audit_join


def experiment(copies, match_b=False):
    orders = [("A", 10000), ("A", 5000), ("B", 8000)]
    customers = [("A",)] * copies + [("C",)] + ([("B",)] if match_b else [])
    left = Counter(k for k, _ in orders)
    right = Counter(k for k, in customers)
    audit = audit_join((n, right[k]) for k, n in left.items())
    projected = sum(row.projected_rows for row in audit)
    missing = sum(row.unmatched_rows for row in audit)
    with sqlite3.connect(":memory:") as db:
        db.executescript("create table orders(k text, cents int); create table customers(k text);")
        db.executemany("insert into orders values (?, ?)", orders)
        db.executemany("insert into customers values (?)", customers)
        actual, cents, unmatched = db.execute(
            "select count(*), sum(cents), sum(customers.k is null) from orders left join customers using(k)").fetchone()
    if (actual, unmatched) != (projected, missing):
        raise RuntimeError("The projection and SQLite disagree")
    return dict(matches=copies, match_b=match_b, unmatched=missing, input_rows=len(orders), projected_rows=projected,
                sql_rows=actual, input_cents=sum(c for _, c in orders), sql_cents=cents)


if __name__ == "__main__":
    print("A matches | B matches | Projected | SQLite | Missing | Before -> After")
    for match_b in (False, True):
        for copies in range(5):
            r = experiment(copies, match_b)
            print(f"{copies:9} | {int(match_b):9} | {r['projected_rows']:9} | {r['sql_rows']:6} | "
                  f"{r['unmatched']:7} | {r['input_cents']/100:.2f} -> {r['sql_cents']/100:.2f}")
