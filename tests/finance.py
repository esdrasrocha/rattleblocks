import random
import unittest
from brdocs.finance import allocate_many


class Allocations(unittest.TestCase):
    def test_preservation(self):
        rng = random.Random(20261220)
        rows = [(10000, 0, 3), (10000, 1000, 7), (0, 0, 1), (5, 5, 6), (1, 0, 100)]
        for _ in range(10000):
            opening = rng.randrange(2**64)
            rows.append((opening, rng.randrange(opening + 1), rng.randint(1, 120)))
        plans = allocate_many(rows)
        for (opening, floor, n), plan in zip(rows, plans, strict=True):
            self.assertEqual((plan.base, plan.extra), divmod(opening - floor, n))
            self.assertEqual(sum(plan.amounts()) + floor, opening)
        self.assertEqual(list(plans[0].amounts()), [3334, 3333, 3333])
        self.assertEqual(list(plans[1].amounts()), [1286]*5 + [1285]*2)

    def test_edges(self):
        bad = [(1, 2, 3), (1, 0, 0), (1, -1, 1), (None, 0, 1),
               (1.2, 0, 1), (True, 0, 1), (2**64, 0, 1), None]
        self.assertEqual(allocate_many(bad), [None]*len(bad))
        n = 2**64-1
        self.assertEqual(allocate_many([(n, 0, n)])[0].base, 1)


if __name__ == "__main__":
    unittest.main()
