import math
import unittest
from decimal import Decimal
from fractions import Fraction

from py_range_parse import Range, parse_range


class StepTest(unittest.TestCase):

    def test_infer_step(self):
        odds = parse_range("[1, 3 .. 9]")
        self.assertEqual(odds, Range(1, 9, step=2))
        self.assertEqual([n for n in range(11) if n in odds], [1, 3, 5, 7, 9])
        self.assertIn(3.0, odds)
        self.assertNotIn(3.5, odds)

    def test_descending_with_unreachable_limit(self):
        values = parse_range("[10,7..0]")
        self.assertEqual((values.start, values.end), (0, 10))
        self.assertEqual([n for n in range(11) if n in values], [1, 4, 7, 10])
        self.assertNotEqual(values, parse_range("[0,3..10]"))

    def test_excluded_bounds(self):
        values = parse_range("]-5,-2..4[")
        self.assertEqual([n for n in range(-5, 5) if n in values], [-2, 1])
        self.assertIn(1, parse_range("]9,7..1]"))
        self.assertNotIn(9, parse_range("]9,7..1]"))

    def test_single_value_and_large_range(self):
        self.assertIn(1, parse_range("[1,3..1]"))
        self.assertNotIn(3, parse_range("[1,3..2]"))
        self.assertIn(10 ** 30, parse_range("[1,4..{}]".format(10 ** 30)))

    def test_equality_and_round_trip(self):
        self.assertEqual(parse_range("[1,2..9]"), Range(1, 9))
        self.assertEqual(parse_range("[1,3..9]"), parse_range("[9,7..1]"))
        self.assertNotEqual(parse_range("[1,3..9]"), Range(1, 9))
        for text in ("[1,3..9[", "]10,7..0]", "[1..9["):
            with self.subTest(text=text):
                values = parse_range(text)
                self.assertEqual(parse_range(str(values)), values)

    def test_invalid_steps(self):
        for text in ("[1,1..5]", "[1,3..0]", "[3,1..5]", "[1,2,3..5]",
                     "[1,..5]", "[1,2.5..5]", "[1,3..inf]", "[1,3..5.5]"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_range(text)

    def test_step_requires_integers(self):
        with self.assertRaises(ValueError):
            Range(1, 5.0, step=2)
        with self.assertRaises(ValueError):
            Range(1, 5, step=0.5)

    def test_number_types(self):
        for text in ("[-5,-2..4]", "[4,1..-5]", "]-5,-2..4[", "[1,3..9]"):
            values = parse_range(text)
            for n in range(-6, 11):
                with self.subTest(text=text, value=n):
                    self.assertEqual(float(n) in values, n in values)
                    self.assertEqual(Decimal(n) in values, n in values)
                    self.assertEqual(Fraction(n) in values, n in values)
                    self.assertNotIn(n + 0.5, values)
                    self.assertNotIn(n + Decimal("0.5"), values)
        self.assertIn(Decimal(-5), parse_range("[-5,-2..4]"))
        self.assertIn(Decimal(10 ** 40), parse_range("[0,2..{}]".format(10 ** 40)))
        self.assertNotIn(math.inf, parse_range("[1,3..9]"))
        self.assertNotIn(math.nan, parse_range("[1,3..9]"))

    def test_comparison(self):
        for text in ("[1,3..9]", "[9,7..1]"):
            with self.subTest(text=text):
                values = parse_range(text)
                self.assertTrue(0.5 < values)
                self.assertTrue(9.5 > values)
                # a value in a gap is not in the range, but neither below nor above it
                for gap in (2, 2.5):
                    self.assertNotIn(gap, values)
                    self.assertFalse(gap < values)
                    self.assertFalse(gap > values)

    def test_comparison_with_unreached_bounds(self):
        # the first and last number in the range count, not the bounds
        for text, first, last in (("[1,3..10]", 1, 9), ("[10,7..0]", 1, 10),
                                  ("]1,3..9]", 3, 9), ("[1,3..9[", 1, 7), ("]-5,-2..4[", -2, 1)):
            values = parse_range(text)
            for n in range(-6, 12):
                with self.subTest(text=text, value=n):
                    self.assertEqual(n < values, n < first)
                    self.assertEqual(n > values, n > last)
