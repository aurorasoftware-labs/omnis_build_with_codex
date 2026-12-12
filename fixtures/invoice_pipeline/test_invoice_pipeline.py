import pytest

from invoice import Invoice, OrderLine, build_invoice
from line_items import Cart, LineItem, summarize
from money import parse_unit_price
from promotions import Coupon, Discount, apply_coupon
from shipping import quote_shipping
from taxes import invoice_tax


@pytest.mark.parametrize(("price", "cents"), [("19.995", 2000), ("1.234", 123), ("0.005", 1)])
def test_unit_price_rounds_half_up(price, cents):
    assert parse_unit_price(price) == cents


@pytest.mark.parametrize("price", ["NaN", "Infinity", "-0.01", "invalid"])
def test_rejects_invalid_unit_prices(price):
    with pytest.raises(ValueError):
        parse_unit_price(price)


def test_cart_extends_each_line_before_building_subtotals():
    items = iter([LineItem("kit", 2000, 2), LineItem("voucher", 1500, 1, False, False, False)])
    assert summarize(items) == Cart(5500, 4000, 4000, 4000, True)


def test_coupon_uses_only_eligible_goods():
    cart = Cart(5500, 4000, 4000, 4000, True)
    assert apply_coupon(cart, Coupon(1000)) == Discount(400, 400)


def test_coupon_cap_and_allocation_across_tax_classes():
    cart = Cart(5000, 2500, 4000, 2500, True)
    assert apply_coupon(cart, Coupon(1000, maximum_discount_cents=300)) == Discount(300, 187)


def test_ineligible_value_cannot_meet_the_coupon_minimum():
    cart = Cart(5500, 4000, 4000, 4000, True)
    assert apply_coupon(cart, Coupon(1000, minimum_eligible_cents=4500)) == Discount()


def test_shipping_threshold_compares_discounted_merchandise():
    cart = Cart(5700, 5700, 5700, 5700, True)
    assert quote_shipping(cart, Discount(201, 201), "remote") == 1250
    assert quote_shipping(cart, Discount(200, 200), "remote") == 0


def test_digital_only_order_has_no_shipping():
    assert quote_shipping(Cart(2500, 0, 0, 0, False), Discount(), "local") == 0


@pytest.mark.parametrize(("region", "tax"), [("local", 348), ("remote", 180)])
def test_tax_uses_discount_allocation_and_regional_shipping_rule(region, tax):
    cart = Cart(5500, 4000, 4000, 4000, True)
    assert invoice_tax(cart, Discount(400, 400), 750, region) == tax


def test_invoice_total_reconciles_every_component():
    assert Invoice(5500, 400, 750, 348).total_cents == 6198


def test_mixed_local_order_end_to_end():
    lines = [OrderLine("kit", "19.995", quantity=2),
             OrderLine("voucher", "15.00", taxable=False, coupon_eligible=False, physical=False)]
    invoice = build_invoice(lines, "local", Coupon(1000))
    assert invoice == Invoice(5500, 400, 750, 348)
    assert invoice.total_cents == 6198


def test_empty_order_has_no_charges():
    assert build_invoice([], "local", Coupon(1000)) == Invoice(0, 0, 0, 0)
