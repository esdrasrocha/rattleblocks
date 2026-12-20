"""Public names, streaming and catalog checks against the installed package."""
import importlib
from itertools import islice
import unittest

import brdocs
import brdocs.spark
import rattleblocks as rb
import rattleblocks.spark as spark


class PublicAPI(unittest.TestCase):
    def test_imports(self):
        self.assertIs(rb.validate_many, brdocs.validate_many)
        self.assertIs(spark.add_validation, brdocs.spark.add_validation)
        for rule in rb.catalog()["rules"].values():
            for entry in ("python", "spark", "coverage_python"):
                if rule.get(entry):
                    module, name = rule[entry].rsplit(".", 1)
                    self.assertTrue(callable(getattr(importlib.import_module(module), name)))

    def test_lazy_order(self):
        rows = ["10000098744", "10000098745", None, "123\n456", "10000098744"]
        seen = []
        def stream():
            for value in rows:
                seen.append(value)
                yield value
        decisions = rb.iter_validate("cpf", stream(), batch_size=2)
        self.assertEqual(seen, [])
        self.assertEqual(next(decisions), True)
        self.assertEqual(len(seen), 2)
        self.assertEqual(list(decisions), [False, None, False, True])
        self.assertEqual(len(seen), len(rows))

    def test_partial_result(self):
        results = rb.iter_validate("cpf", ["10000098744", None, 5], batch_size=2)
        self.assertEqual(list(islice(results, 2)), [True, None])
        with self.assertRaises(TypeError):
            next(results)

    def test_policies(self):
        # A policy identifier changes only when accepted inputs or decisions change.
        self.assertEqual(brdocs.POLICY, {"cpf": "brdocs/cpf/v1", "cnpj": "brdocs/cnpj/v1"})
        for key in brdocs.POLICY:
            rows = [None, "bad", ""]
            self.assertEqual(list(rb.iter_validate(key, rows, batch_size=1)), [None, False, False])


if __name__ == "__main__":
    unittest.main()
