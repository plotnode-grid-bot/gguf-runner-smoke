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
        self.fn = load().bracket_ok

    def test_empty(self):
        self.assertTrue(self.fn(""))

    def test_nested(self):
        self.assertTrue(self.fn("([a])"))

    def test_mixed_text(self):
        self.assertTrue(self.fn("{[ok]} (fine)"))

    def test_crossed(self):
        self.assertFalse(self.fn("([)]"))

    def test_unclosed(self):
        self.assertFalse(self.fn("("))

    def test_closer_first(self):
        self.assertFalse(self.fn(")("))

    def test_wrong_closer(self):
        self.assertFalse(self.fn("(]"))

    def test_no_brackets(self):
        self.assertTrue(self.fn("no brackets"))

if __name__ == "__main__":
    unittest.main(verbosity=2)
