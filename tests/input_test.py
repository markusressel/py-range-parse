import math
import unittest
from decimal import Decimal
from fractions import Fraction

from py_range_parse import Range, parse_range


class InputTest(unittest.TestCase):

    def test_no_input(self):
        for text in (None, "", " \t\n"):
            with self.subTest(text=text):
                self.assertIsNone(parse_range(text))

    def test_valid_text(self):
        for text, expected in (
                ("[1..5]", Range(1, 5)),
                ("[+1..5]", Range(1, 5)),
                (" [ - 5 .. 5 ] ", Range(-5, 5)),
                ("[1_000..2_000]", Range(1000, 2000)),
                ("[.5 .. 1.]", Range(0.5, 1.0)),
                ("[1 .. .5]", Range(0.5, 1.0)),
                ("[1e3..2.5E3]", Range(1000.0, 2500.0)),
                ("[1e-7..1]", Range(1e-7, 1.0)),
                ("[-inf..+inf]", Range(-math.inf, math.inf)),
                ("[-Infinity..INF]", Range(-math.inf, math.inf)),
                ("[-∞..∞]", Range(-math.inf, math.inf)),
                ("]5..1]", Range(1, 5, True, False))):
            with self.subTest(text=text):
                self.assertEqual(parse_range(text), expected)

    def test_type(self):
        self.assertFalse(parse_range("[1..5]").is_float)
        for text in ("[1.0..5]", "[1..5.0]", "[1e3..5]", "[1..inf]"):
            with self.subTest(text=text):
                self.assertTrue(parse_range(text).is_float)

    def test_invalid_text(self):
        for text in ("[", "]", "[]", "[..]", "[1..]", "[..5]", "[1]", "[1.5]", "[1..2..3]",
                     "1..5", "(1..5)", "[1..5", "1..5]", "[1..5]x", "[[1..5]]", "[a..b]", "[0x10..20]",
                     # not a clear end of the first number
                     "[1...5]", "[1....5]", "[1.0...3]",
                     # only looks like infinity
                     "[info..5]", "[5inf..1]", "[--inf..1]",
                     "[nan..1]", "[1..nan]", "[1e999..1]",
                     "[1,3,5..9]", "[1,3..9.0]", "[1.0,3..9]", "[1,..9]", "[,3..9]", "[1..3,9]", "[1,3..inf]"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_range(text)

    def test_input_is_not_text(self):
        for value in (5, b"[1..5]", ["[1..5]"]):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    parse_range(value)

    def test_bounds_of_other_types(self):
        self.assertEqual(Range(Decimal("1.5"), Decimal("5.5")), Range(1.5, 5.5))
        self.assertEqual(Range(Fraction(1, 2), 5), Range(0.5, 5.0))
        self.assertIn(2.5, Range(Decimal("1.5"), 5))
        self.assertEqual(str(Range(True, 5)), "[1..5]")

    def test_invalid_bounds(self):
        for start, end in ((math.nan, 1), (1, math.nan), (Decimal("nan"), 1)):
            with self.subTest(start=start, end=end):
                with self.assertRaises(ValueError):
                    Range(start, end)
        for start, end in (("1", "5"), (None, 5), (1, None), (1, [5]), (1j, 5)):
            with self.subTest(start=start, end=end):
                with self.assertRaises(TypeError):
                    Range(start, end)

    def test_text_as_value(self):
        for int_or_float in (Range(0, 5), Range(0.0, 5.0)):
            with self.subTest(range=str(int_or_float)):
                self.assertIn("3", int_or_float)
                self.assertIn(" 3.0 ", int_or_float)
                self.assertTrue("5.5" > int_or_float)
                self.assertTrue("-0.5" < int_or_float)
                self.assertTrue("inf" > int_or_float)
                self.assertRaises(ValueError, int_or_float.__contains__, "a")
                self.assertRaises(ValueError, int_or_float.__contains__, "")
        self.assertNotIn("3.5", Range(0, 5))
        self.assertIn("3.5", Range(0.0, 5.0))

    def test_nan_is_nowhere(self):
        for values in (Range(0, 5), Range(1, 9, step=2), Range(-math.inf, math.inf)):
            for nan in (math.nan, Decimal("nan"), "nan"):
                with self.subTest(range=str(values), nan=repr(nan)):
                    self.assertNotIn(nan, values)
                    self.assertFalse(nan < values)
                    self.assertFalse(nan > values)

    def test_values_without_order(self):
        for values in (Range(0, 5), Range(0.0, 5.0)):
            for value in (None, [1], 1j, Range(1, 2)):
                with self.subTest(range=str(values), value=repr(value)):
                    self.assertRaises(TypeError, lambda: value in values)
                    self.assertRaises(TypeError, lambda: values < value)
                    self.assertRaises(TypeError, lambda: values > value)

    def test_large_numbers(self):
        self.assertTrue(10 ** 400 > Range(0.0, 5.0))
        self.assertIn(10 ** 400, Range(-math.inf, math.inf))
        # equal once converted to a float
        self.assertNotIn(2 ** 53 + 1, Range(0.0, float(2 ** 53)))

    def test_text_can_be_parsed(self):
        for values in (Range(1e16, 2e16), Range(1e-7, 1), Range(-math.inf, 1e22), Range(0.1, 0.3, False, True),
                       Range(-0.0, 1), Range(5, 5, False, False), Range(True, 5), Range(10, 0, True, False, -3)):
            with self.subTest(range=str(values)):
                self.assertEqual(parse_range(str(values)), values)

    def test_equality_with_other_types(self):
        for value in (3, None, "[0..5]", [0, 5]):
            with self.subTest(value=value):
                self.assertNotEqual(Range(0, 5), value)
