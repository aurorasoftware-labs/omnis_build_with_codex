"""Compute a capped discount and allocate it across taxable and exempt goods."""
from dataclasses import dataclass

from line_items import Cart
from money import percentage


@dataclass(frozen=True)
class Coupon:
    rate_bps: int
    minimum_eligible_cents: int = 0
    maximum_discount_cents: int | None = None

    def __post_init__(self) -> None:
        if not 0 <= self.rate_bps <= 10_000 or self.minimum_eligible_cents < 0:
            raise ValueError("Invalid coupon")
        if self.maximum_discount_cents is not None and self.maximum_discount_cents < 0:
            raise ValueError("Invalid discount cap")


@dataclass(frozen=True)
class Discount:
    total_cents: int = 0
    taxable_share_cents: int = 0


def apply_coupon(cart: Cart, coupon: Coupon | None) -> Discount:
    if coupon is None or not cart.eligible_cents or cart.eligible_cents < coupon.minimum_eligible_cents:
        return Discount()
    amount = percentage(cart.gross_cents, coupon.rate_bps)
    if coupon.maximum_discount_cents is not None:
        amount = min(amount, coupon.maximum_discount_cents)
    amount = min(amount, cart.eligible_cents)
    taxable_share = amount * cart.eligible_taxable_cents // cart.eligible_cents
    return Discount(amount, taxable_share)
