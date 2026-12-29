import math
import operator
import re
from decimal import Decimal
from numbers import Integral, Number
from typing import Any, Optional, Union

RANGE_START_INCLUSIVE = "["
RANGE_START_EXCLUSIVE = "]"
RANGE_END_INCLUSIVE = "]"
RANGE_END_EXCLUSIVE = "["

RANGE_INDICATOR = ".."

INTEGER_PATTERN = re.compile(r"[+-]?\d+(_\d+)*")


class Range:
    """
    Class to encapsulate a range
    """
    is_float = False

    def __init__(
        self,
        start: Union[float, int],
        end: Union[float, int],
        start_inclusive: bool = True,
        end_inclusive: bool = True,
        step: Optional[int] = None
    ):
        start, end = self._to_bound(start), self._to_bound(end)
        self._step = 1
        self._offset = 0
        if step is not None:
            if not all(isinstance(n, Integral) for n in (start, end, step)):
                raise ValueError("Stepped ranges require integers")
            step = int(step)
            if step == 0 or (end - start) * step < 0:
                raise ValueError("The step must be nonzero and point toward the end")
            # Keep the original alignment even if the lower bound is not a member.
            self._step = abs(step)
            self._offset = start % self._step

        if start > end:
            self.start = end
            self.end = start
            self.start_inclusive = end_inclusive
            self.end_inclusive = start_inclusive
        else:
            self.start = start
            self.end = end
            self.start_inclusive = start_inclusive
            self.end_inclusive = end_inclusive

        self._ensure_typing()

    def _ensure_typing(self):
        if isinstance(self.start, float) or isinstance(self.end, float):
            self.start = float(self.start)
            self.end = float(self.end)
            self.is_float = True

    @staticmethod
    def _to_bound(value: Any) -> Union[int, float]:
        """
        Any integer type (e.g. of numpy) becomes an int, any other number (e.g. a Decimal) a float.
        """
        if not isinstance(value, Number):
            raise TypeError("The bounds of a range must be numbers, not {!r}".format(value))
        value = int(value) if isinstance(value, Integral) else float(value)
        if value != value:
            raise ValueError("NaN can't be a bound of a range")
        return value

    @staticmethod
    def _to_number(value: Any) -> Any:
        """
        Numbers are compared as they are: converting them to the type of the range would cut off
        decimals and fail for infinity. Text is read like the bounds of a range.
        """
        if isinstance(value, str):
            return _parse_value(value.strip())
        if isinstance(value, Decimal) and value.is_nan():
            # comparing a Decimal NaN raises an error, unlike a float NaN
            return math.nan
        return value if isinstance(value, Number) else float(value)

    @property
    def start_comparison_operator(self) -> operator:
        if self.start_inclusive:
            return operator.le
        else:
            return operator.lt

    @property
    def end_comparison_operator(self) -> operator:
        if self.end_inclusive:
            return operator.le
        else:
            return operator.lt

    def __contains__(self, item: Union[int, float]) -> bool:
        item = self._to_number(item)
        in_start = self.start_comparison_operator(self.start, item)
        in_end = self.end_comparison_operator(item, self.end)
        if not (in_start and in_end):
            return False
        if self.is_float:
            return True
        # Decimal rounds its % and gives it the sign of the value, so only use it on an int.
        whole = int(item)
        return whole == item and whole % self._step == self._offset

    def __eq__(self, other):
        if not isinstance(other, Range):
            return False

        return (self.start == other.start and
                self.end == other.end and
                self.start_inclusive == other.start_inclusive and
                self.end_inclusive == other.end_inclusive and
                self._step == other._step and
                self._offset == other._offset and
                self.is_float == other.is_float)

    def __gt__(self, other):
        other = self._to_number(other)
        if self.is_float:
            return self.start > other if self.start_inclusive else self.start >= other
        # the first integer in the range
        first = self.start if self.start_inclusive else self.start + 1
        first += (self._offset - first) % self._step
        return first > other

    def __lt__(self, other):
        other = self._to_number(other)
        if self.is_float:
            return self.end < other if self.end_inclusive else self.end <= other
        # the last integer in the range
        last = self.end if self.end_inclusive else self.end - 1
        last -= (last - self._offset) % self._step
        return last < other

    def __str__(self):
        start, end = self.start, self.end
        left, right = self.start_inclusive, self.end_inclusive
        step = self._step
        if step != 1 and start % step != self._offset:
            # Only the upper bound can anchor this progression.
            start, end = end, start
            left, right = right, left
            step = -step

        result = RANGE_START_INCLUSIVE if left else RANGE_START_EXCLUSIVE
        result += str(start)
        if step != 1:
            result += "," + str(start + step)
        result += RANGE_INDICATOR + str(end)
        result += RANGE_END_INCLUSIVE if right else RANGE_END_EXCLUSIVE
        return result


def _parse_value(value: str) -> Union[int, float]:
    if INTEGER_PATTERN.fullmatch(value):
        return int(value)

    result = float(value.replace("∞", "inf"))
    if math.isinf(result) and not re.search("inf|∞", value, re.IGNORECASE):
        raise ValueError("Number is too large: {}".format(value))
    return result


def parse_range(text: str) -> Optional[Range]:
    """
    Tries to parse the given text input.

    :param text:
    :return: - Range, if the input can be represented using a single range
             - None, if the input was None or no input was found
    :raises: ValueError if the input could not be parsed
    """
    if text is None:
        return None

    # "1...5" could mean 1 to 5 or 1 to .5
    if "..." in text:
        raise ValueError("Use two dots between the values, and a space before a decimal point: {}".format(text))

    # remove any whitespace
    text = re.sub(r"\s+", "", text, flags=re.UNICODE)
    if len(text) <= 0:
        return None

    if text[0] not in {RANGE_START_INCLUSIVE, RANGE_START_EXCLUSIVE}:
        raise ValueError("Unexpected start character '{}'!: {}".format(text[0], text))

    if text[-1] not in {RANGE_END_INCLUSIVE, RANGE_END_EXCLUSIVE}:
        raise ValueError("Unexpected end character '{}'!: {}".format(text[-1], text))

    # remove first and last char and split by item delimiter
    start_inclusive = text[0] == RANGE_START_INCLUSIVE
    end_inclusive = text[-1] == RANGE_END_INCLUSIVE

    parts = text[1:-1].split(RANGE_INDICATOR)
    if len(parts) != 2:
        raise ValueError("Expected two values separated by '{}': {}".format(RANGE_INDICATOR, text))

    try:
        values = [_parse_value(value) for value in parts[0].split(",")]
        end = _parse_value(parts[1])
    except ValueError as e:
        raise ValueError("Invalid value in {}: {}".format(text, e)) from e

    if len(values) > 2:
        raise ValueError("Expected at most two values before '{}': {}".format(RANGE_INDICATOR, text))
    step = None
    if len(values) == 2:
        if not all(isinstance(value, int) for value in (*values, end)):
            raise ValueError("Stepped ranges require integers: {}".format(text))
        step = values[1] - values[0]

    return Range(values[0], end, start_inclusive, end_inclusive, step)
