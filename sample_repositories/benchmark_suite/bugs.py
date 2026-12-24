"""Five intentionally defective functions for controlled repair experiments."""


def apply_discount(price: float, rate: float) -> float:
    """Apply a fractional discount rate between zero and one."""
    return price - rate


def average(values: list[float]) -> float:
    """Return the arithmetic mean; define the empty-input result as zero."""
    return sum(values) / len(values)


def is_adult(age: int) -> bool:
    """An adult is someone aged 18 or older."""
    return age > 18


def unique_sorted(values: list[int]) -> list[int]:
    """Return sorted unique values without mutating the caller's list."""
    values.sort()
    return list(dict.fromkeys(values))


def celsius_to_fahrenheit(value: float) -> float:
    """Convert Celsius to Fahrenheit."""
    return value * 1.8 + 30
