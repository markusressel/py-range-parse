import math
import operator
import re
from numbers import Number
from typing import Any, Optional, Union

RANGE_START_INCLUSIVE = "["
RANGE_START_EXCLUSIVE = "]"
RANGE_END_INCLUSIVE = "]"
RANGE_END_EXCLUSIVE = "["

RANGE_INDICATOR = ".."

FLOAT_INDICATOR = "."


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
        self._step = 1
        self._offset = 0
        if step is not None:
            if not all(isinstance(n, int) for n in (start, end, step)):
                raise ValueError("Stepped ranges require integers")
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

    def _to_number(self, value: Any) -> Any:
        """
        Numbers are compared as they are: converting them to the type of the range would cut off
        decimals and fail for infinity. Anything else, e.g. a str, is converted.
        """
        if isinstance(value, Number):
            return value
        return float(value) if self.is_float else int(value)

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
    if "inf" in value or "∞" in value:
        result = math.inf
        if value.startswith("-"):
            result = -result
    elif FLOAT_INDICATOR in value:
        result = float(value)
    else:
        result = int(value)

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

    segment = text[1:-1]
    start, end = segment.split(RANGE_INDICATOR)
    if "," in start:
        first, second = map(int, start.split(","))
        return Range(first, int(end), start_inclusive, end_inclusive, step=second - first)

    start = _parse_value(start)
    end = _parse_value(end)

    return Range(start, end, start_inclusive, end_inclusive)
