import os
import unittest
import importlib.util

def load():
    path = os.environ["SOLUTION_PATH"]
    spec = importlib.util.spec_from_file_location("solution", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

class Tests(unittest.TestCase):
    def setUp(self):
        self.fn = load().stable_dedupe

    def test_empty(self):
        self.assertEqual(self.fn([]), [])

    def test_order(self):
        self.assertEqual(self.fn(["b", "a", "b", "c", "a"]), ["b", "a", "c"])

    def test_all_same(self):
        self.assertEqual(self.fn([1, 1, 1]), [1])

    def test_already_unique(self):
        self.assertEqual(self.fn([3, 2, 1]), [3, 2, 1])

    def test_tuples(self):
        self.assertEqual(self.fn([(1, 2), (1, 3), (1, 2)]), [(1, 2), (1, 3)])

    def test_does_not_mutate(self):
        src = ["a", "a", "b"]
        self.assertEqual(self.fn(src), ["a", "b"])
        self.assertEqual(src, ["a", "a", "b"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
