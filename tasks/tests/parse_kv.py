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
        self.fn = load().parse_kv

    def test_empty(self):
        self.assertEqual(self.fn(""), {})

    def test_basic(self):
        self.assertEqual(self.fn("a=1, b=two"), {"a": "1", "b": "two"})

    def test_extra_equals(self):
        self.assertEqual(self.fn("eq=a=b"), {"eq": "a=b"})

    def test_skip_junk(self):
        self.assertEqual(self.fn("a=1, , novalue, =noval, b=2"), {"a": "1", "b": "2"})

    def test_last_key_wins(self):
        self.assertEqual(self.fn("a=1, a=2"), {"a": "2"})

    def test_spaces(self):
        self.assertEqual(self.fn(" a = 1 , b = two "), {"a": "1", "b": "two"})

if __name__ == "__main__":
    unittest.main(verbosity=2)
