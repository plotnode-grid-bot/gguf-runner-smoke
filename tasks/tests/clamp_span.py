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
        self.fn = load().clamp_span

    def test_basic(self):
        self.assertEqual(self.fn([1, 5, 9], 3, 7), [3, 5, 7])

    def test_inclusive(self):
        self.assertEqual(self.fn([3, 7], 3, 7), [3, 7])

    def test_swap_bounds(self):
        self.assertEqual(self.fn([1, 5, 9], 7, 3), [3, 5, 7])

    def test_empty(self):
        self.assertEqual(self.fn([], 0, 1), [])

    def test_negatives(self):
        self.assertEqual(self.fn([-5, 0, 5], -2, 2), [-2, 0, 2])

    def test_does_not_mutate(self):
        src = [1, 5, 9]
        self.assertEqual(self.fn(src, 3, 7), [3, 5, 7])
        self.assertEqual(src, [1, 5, 9])

if __name__ == "__main__":
    unittest.main(verbosity=2)
