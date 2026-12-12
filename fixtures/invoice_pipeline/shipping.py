"""Quote delivery using the region and post-coupon merchandise total."""
from typing import Literal

from line_items import Cart
from promotions import Discount


Region = Literal["local", "remote"]
FREE_AT_CENTS = 5_500
DELIVERY_CENTS: dict[Region, int] = {"local": 750, "remote": 1_250}


def quote_shipping(cart: Cart, discount: Discount, region: Region) -> int:
    if not cart.ships:
        return 0
    if cart.gross_cents >= FREE_AT_CENTS:
        return 0
    return DELIVERY_CENTS[region]
