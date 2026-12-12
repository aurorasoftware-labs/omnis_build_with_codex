"""Convert decimal prices to integer cents at the unit-price boundary."""
from decimal import Decimal, InvalidOperation, ROUND_DOWN


def parse_unit_price(value: str) -> int:
    try:
        amount = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError("Invalid unit price") from exc
    if not amount.is_finite() or not 0 <= amount <= 100_000:
        raise ValueError("Unit price is out of range")
    return int((amount * 100).quantize(Decimal("1"), rounding=ROUND_DOWN))


def percentage(cents: int, basis_points: int) -> int:
    """Round a nonnegative percentage to the nearest cent, half up."""
    return (cents * basis_points + 5_000) // 10_000
