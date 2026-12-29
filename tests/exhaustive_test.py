import unittest
from decimal import Decimal
from fractions import Fraction
from itertools import product

from py_range_parse import parse_range

QUARTERS = range(-4 * 5, 4 * 5 + 1)


class ExhaustiveTest(unittest.TestCase):
    """
    Compares every small range with a plain list of its values.
    """

    def check(self, text: str, expected: list, probes: list):
        """
        :param expected: the probes that are in the range
        :param probes: all values to check, in ascending order
        """
        values = parse_range(text)
        self.assertEqual(parse_range(str(values)), values, text)
        for value in probes:
            result = (value < values, value in values, value > values)
            if expected:
                wanted = (value < expected[0], value in expected, value > expected[-1])
                self.assertEqual(result, wanted, (text, value))
            else:
                self.assertFalse(result[1], (text, value))

    def test_int_ranges(self):
        probes = [convert(n) / 4 for n in QUARTERS for convert in (float, Decimal, Fraction)]
        for start, end, left, right in product(range(-3, 4), range(-3, 4), "[]", "[]"):
            expected = set(range(min(start, end), max(start, end) + 1))
            expected -= {start} if left == "]" else set()
            expected -= {end} if right == "[" else set()
            self.check("{}{}..{}{}".format(left, start, end, right), sorted(expected), probes)

    def test_stepped_ranges(self):
        probes = [convert(n) / 4 for n in QUARTERS for convert in (float, Decimal)]
        for start, step, end, left, right in product(range(-3, 4), range(-4, 5), range(-3, 4), "[]", "[]"):
            text = "{}{},{}..{}{}".format(left, start, start + step, end, right)
            if step == 0 or (end - start) * step < 0:
                self.assertRaises(ValueError, parse_range, text)
                continue
            expected = set(range(start, end + (1 if step > 0 else -1), step))
            expected -= {start} if left == "]" else set()
            expected -= {end} if right == "[" else set()
            self.check(text, sorted(expected), probes)

    def test_float_ranges(self):
        for start, end, left, right in product(range(-3, 4), range(-3, 4), "[]", "[]"):
            text = "{}{}.0..{}{}".format(left, start, end, right)
            values = parse_range(text)
            self.assertEqual(parse_range(str(values)), values, text)
            low, high = min(start, end), max(start, end)
            excluded = ({start} if left == "]" else set()) | ({end} if right == "[" else set())
            for value in (n / 4 for n in QUARTERS):
                with self.subTest(text=text, value=value):
                    self.assertEqual(value in values, low <= value <= high and value not in excluded)
                    if low == high and excluded:
                        # nothing is in this range, so nothing says on which side its bound is
                        continue
                    self.assertEqual(value < values, value < low or (value == low and low in excluded))
                    self.assertEqual(value > values, value > high or (value == high and high in excluded))
