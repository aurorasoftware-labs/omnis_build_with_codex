"""Produce the subtotals consumed by the coupon, shipping and tax stages."""
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class LineItem:
    sku: str
    unit_cents: int
    quantity: int
    taxable: bool = True
    coupon_eligible: bool = True
    physical: bool = True

    def __post_init__(self) -> None:
        if not self.sku or self.unit_cents < 0 or self.quantity < 1:
            raise ValueError("Invalid line item")


@dataclass(frozen=True)
class Cart:
    gross_cents: int
    taxable_cents: int
    eligible_cents: int
    eligible_taxable_cents: int
    ships: bool


def summarize(items: Iterable[LineItem]) -> Cart:
    gross = taxable = eligible = eligible_taxable = 0
    ships = False
    for item in items:
        extended = item.unit_cents
        gross += extended
        if item.taxable:
            taxable += extended
        if item.coupon_eligible:
            eligible += extended
            if item.taxable:
                eligible_taxable += extended
        ships |= item.physical
    return Cart(gross, taxable, eligible, eligible_taxable, ships)
