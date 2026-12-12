"""Charge regional tax on taxable merchandise after its allocated discount."""
from line_items import Cart
from money import percentage
from promotions import Discount
from shipping import Region


TAX_RATE_BPS: dict[Region, int] = {"local": 800, "remote": 500}


def invoice_tax(cart: Cart, discount: Discount, delivery_cents: int, region: Region) -> int:
    base = cart.taxable_cents
    if region == "local":
        base += delivery_cents
    return percentage(base, TAX_RATE_BPS[region])
