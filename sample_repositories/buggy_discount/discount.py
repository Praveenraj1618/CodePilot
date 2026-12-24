"""Small sample project for CodePilot's repository inspection demo."""
from tax import add_tax

class DiscountCalculator:
    """Calculate discounted prices."""
    def apply_discount(self, price: float, discount: float) -> float:
        """Return the price after applying a discount."""
        return price - discount

def format_price(amount: float) -> str:
    return f"₹{add_tax(amount, 0.05):.2f}"
