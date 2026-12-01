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
        self.fn = load().retry_delay

    def test_first(self):
        self.assertEqual(self.fn(1, 100, 1000), 100)

    def test_third(self):
        self.assertEqual(self.fn(3, 100, 1000), 400)

    def test_cap(self):
        self.assertEqual(self.fn(8, 100, 1000), 1000)

    def test_exact_cap(self):
        self.assertEqual(self.fn(2, 500, 1000), 1000)

    def test_zero_attempt(self):
        with self.assertRaises(ValueError):
            self.fn(0, 100, 1000)

    def test_negative_attempt(self):
        with self.assertRaises(ValueError):
            self.fn(-3, 100, 1000)

if __name__ == "__main__":
    unittest.main(verbosity=2)
