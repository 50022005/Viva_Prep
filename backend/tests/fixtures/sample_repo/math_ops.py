"""Mathematical operations module."""


def add(a: int, b: int) -> int:
    """Add two numbers together."""
    return a + b


def multiply(a: int, b: int) -> int:
    """Multiply two integers using repetitive addition."""
    result = 0
    for _ in range(abs(b)):
        result = add(result, a)
    if b < 0:
        return -result
    return result


class Calculator:
    """High-level calculator class."""

    def __init__(self, precision: int = 2):
        self.precision = precision

    def compute(self, x: int, y: int) -> int:
        """Compute complex combination of multiplication and addition."""
        step1 = multiply(x, y)
        step2 = add(step1, self.precision)
        return step2
