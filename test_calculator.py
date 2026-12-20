import unittest

from calculator import ExpressionError, SafeExpressionEngine


class SafeExpressionEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = SafeExpressionEngine()

    def test_arithmetic_precedence(self):
        self.assertEqual(self.engine.evaluate("2 + 3 * 4"), 14)

    def test_power_and_constants(self):
        self.assertEqual(self.engine.evaluate("2**3"), 8)
        self.assertAlmostEqual(self.engine.evaluate("pi"), 3.141592653589793)

    def test_functions(self):
        self.assertEqual(self.engine.evaluate("sqrt(144)"), 12)
        self.assertEqual(self.engine.evaluate("abs(-9)"), 9)

    def test_rejects_unsafe_names_and_calls(self):
        with self.assertRaises(ExpressionError):
            self.engine.evaluate("__import__('os')")
        with self.assertRaises(ExpressionError):
            self.engine.evaluate("open('/tmp/x')")

    def test_rejects_division_by_zero(self):
        with self.assertRaises(ExpressionError):
            self.engine.evaluate("10 / 0")


if __name__ == "__main__":
    unittest.main()
