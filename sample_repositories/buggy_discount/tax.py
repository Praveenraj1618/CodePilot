"""Tax helpers used by the sample pricing package."""

def add_tax(amount: float, rate: float) -> float:
    return amount * (1 + rate)
