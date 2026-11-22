"""Service coordinator module."""

from math_ops import Calculator, add


def run_pipeline(x: int, y: int, mode: str = "fast") -> int:
    """Execute computational pipeline with branching."""
    calc = Calculator(precision=1)
    if mode == "fast":
        return calc.compute(x, y)
    else:
        # Fallback mode
        extra = add(x, y)
        return calc.compute(x, extra)
