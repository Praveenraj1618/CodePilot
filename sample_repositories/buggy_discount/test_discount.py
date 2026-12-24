from discount import DiscountCalculator


def test_discount_is_applied_as_a_rate():
    calculator = DiscountCalculator()
    assert calculator.apply_discount(100.0, 0.20) == 80.0
