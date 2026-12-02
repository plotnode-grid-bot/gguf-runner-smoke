"""Wilson interval and exact McNemar against known values."""
import unittest

from v3.board.stats import mcnemar_exact, wilson


class WilsonTest(unittest.TestCase):
    def close(self, got, want, places=4):
        self.assertAlmostEqual(got[0], want[0], places=places)
        self.assertAlmostEqual(got[1], want[1], places=places)

    def test_known_values(self):
        # Newcombe (1998), Statistics in Medicine 17:857, method 3, examples.
        self.close(wilson(81, 263), (0.2553, 0.3662))
        self.close(wilson(15, 148), (0.0624, 0.1605))
        self.close(wilson(0, 20), (0.0, 0.1611))
        self.close(wilson(1, 29), (0.0061, 0.1718))
        # Symmetric case.
        self.close(wilson(5, 10), (0.2366, 0.7634))

    def test_edges(self):
        self.assertEqual(wilson(0, 0), (0.0, 1.0))
        lo, hi = wilson(10, 10)
        self.assertAlmostEqual(hi, 1.0)
        self.assertAlmostEqual(lo, 0.7225, places=4)
        with self.assertRaises(ValueError):
            wilson(11, 10)


class McNemarTest(unittest.TestCase):
    def test_known_values(self):
        self.assertAlmostEqual(mcnemar_exact(1, 6), 0.125)          # 2 * (1 + 7) / 128
        self.assertAlmostEqual(mcnemar_exact(0, 5), 0.0625)         # 2 / 32
        self.assertAlmostEqual(mcnemar_exact(2, 10), 158 / 4096)   # 2 * (1 + 12 + 66) / 4096
        self.assertAlmostEqual(mcnemar_exact(10, 2), mcnemar_exact(2, 10))
        self.assertEqual(mcnemar_exact(0, 0), 1.0)
        self.assertEqual(mcnemar_exact(3, 3), 1.0)
        self.assertAlmostEqual(mcnemar_exact(0, 4), 0.125)
        self.assertAlmostEqual(mcnemar_exact(0, 6), 0.03125)

    def test_negative(self):
        with self.assertRaises(ValueError):
            mcnemar_exact(-1, 2)


if __name__ == "__main__":
    unittest.main()
