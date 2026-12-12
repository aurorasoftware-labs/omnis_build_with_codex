"""Build an itemized invoice from an order and its regional policies."""
from dataclasses import dataclass
from typing import Iterable

from line_items import LineItem, summarize
from money import parse_unit_price
from promotions import Coupon, apply_coupon
from shipping import Region, quote_shipping
from taxes import invoice_tax


@dataclass(frozen=True)
class OrderLine:
    sku: str
    unit_price: str
    quantity: int = 1
    taxable: bool = True
    coupon_eligible: bool = True
    physical: bool = True

    def normalize(self) -> LineItem:
        return LineItem(self.sku, parse_unit_price(self.unit_price), self.quantity,
                        self.taxable, self.coupon_eligible, self.physical)


@dataclass(frozen=True)
class Invoice:
    subtotal_cents: int
    discount_cents: int
    delivery_cents: int
    tax_cents: int

    @property
    def total_cents(self) -> int:
        return self.subtotal_cents - self.discount_cents + self.delivery_cents


def build_invoice(lines: Iterable[OrderLine], region: Region, coupon: Coupon | None = None) -> Invoice:
    cart = summarize(line.normalize() for line in lines)
    discount = apply_coupon(cart, coupon)
    delivery = quote_shipping(cart, discount, region)
    tax = invoice_tax(cart, discount, delivery, region)
    return Invoice(cart.gross_cents, discount.total_cents, delivery, tax)
