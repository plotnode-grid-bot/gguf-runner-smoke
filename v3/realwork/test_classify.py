import unittest

import classify
import extract_tasks as ex


def rec(**kw):
    base = {"file": "src/a.rs", "in_test_code": False, "function_short_name": "f", "function_source": "fn f() {}",
            "features": {"touches_io": [], "in_main_rs": False, "display_or_debug_fmt": False}}
    base.update(kw)
    return base


class ClassifyTests(unittest.TestCase):
    def test_pure(self):
        self.assertEqual(classify.classify(rec()), "pure")

    def test_test_code(self):
        self.assertEqual(classify.classify(rec(file="crates/x/tests/t.rs")), "test_or_generated")
        self.assertEqual(classify.classify(rec(in_test_code=True)), "test_or_generated")

    def test_io_direct_main_and_via_helper(self):
        f = rec()["features"]
        self.assertEqual(classify.classify(rec(features=dict(f, touches_io=["std::fs"]))), "needs_io")
        self.assertEqual(classify.classify(rec(features=dict(f, in_main_rs=True))), "needs_io")
        self.assertEqual(classify.classify(rec(function_source="fn f() { run(1) }"), {"run"}), "needs_io")

    def test_display(self):
        f = rec()["features"]
        self.assertEqual(classify.classify(rec(features=dict(f, display_or_debug_fmt=True))), "display_fmt")

    def test_feature_detection(self):
        feats = ex.features("fn x() { std::fs::read(p); }", "x", "src/a.rs", {"genre": "FnValue"})
        self.assertTrue(feats["touches_io"])


if __name__ == "__main__":
    unittest.main()
