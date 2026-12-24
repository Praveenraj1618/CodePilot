from bugs import (
    apply_discount,
    average,
    celsius_to_fahrenheit,
    is_adult,
    unique_sorted,
)


def test_fractional_discount_rate():
    assert apply_discount(100.0, 0.20) == 80.0


def test_average_of_empty_list_is_zero():
    assert average([]) == 0.0


def test_adult_boundary_includes_age_18():
    assert is_adult(18) is True


def test_unique_sorted_does_not_mutate_input():
    original = [3, 1, 3, 2]
    result = unique_sorted(original)
    assert result == [1, 2, 3]
    assert original == [3, 1, 3, 2]


def test_celsius_zero_is_32_fahrenheit():
    assert celsius_to_fahrenheit(0) == 32.0
