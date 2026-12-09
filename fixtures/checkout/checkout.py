"""Deliberately defective checkout logic for the OMNIS demonstration.

This fixture is read as source text by OMNIS. It must only be executed inside
the future sandbox runner. The percentage coupon should apply to the subtotal.
"""


def total_price(prices: list[float], discount_percent: float) -> float:
    if not 0 <= discount_percent <= 100:
        raise ValueError("Discount must be between 0 and 100")
    subtotal = sum(prices)
    return round(subtotal - discount_percent, 2)
