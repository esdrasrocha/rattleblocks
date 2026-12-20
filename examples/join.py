"""Run with python examples/join.py after installing the release wheel."""
from collections import Counter
import sqlite3

from brdocs.guard import left_join_rows


def experiment(copies):
    orders = [("A", 10000), ("A", 5000), ("B", 8000)]
    customers = [("A",)] * copies + [("C",)]
    left = Counter(k for k, _ in orders)
    right = Counter(k for k, in customers)
    projected = sum(left_join_rows((n, right[k]) for k, n in left.items()))
    with sqlite3.connect(":memory:") as db:
        db.executescript("create table orders(k text, cents int); create table customers(k text);")
        db.executemany("insert into orders values (?, ?)", orders)
        db.executemany("insert into customers values (?)", customers)
        actual, cents = db.execute(
            "select count(*), sum(cents) from orders left join customers using(k)").fetchone()
    if actual != projected:
        raise RuntimeError("The projection and SQLite disagree")
    return dict(matches=copies, input_rows=len(orders), projected_rows=projected,
                sql_rows=actual, input_cents=sum(c for _, c in orders), sql_cents=cents)


if __name__ == "__main__":
    print("Matches for A | Input rows | Rattle projection | SQLite rows | Before -> After")
    for copies in range(5):
        r = experiment(copies)
        print(f"{copies:13} | {r['input_rows']:10} | {r['projected_rows']:17} | {r['sql_rows']:11} | "
              f"{r['input_cents']/100:.2f} -> {r['sql_cents']/100:.2f}")
