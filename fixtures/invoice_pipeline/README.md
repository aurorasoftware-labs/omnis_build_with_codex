# Invoice pipeline

The invoice takes an order and returns an itemized subtotal, coupon discount, delivery charge and tax. The tests express six independent contracts and an end-to-end case. Use an isolated runner to execute `python -m pytest -q` against the snapshot.

1. Round each quoted unit price half up to cents before applying quantity.
2. Extend each line by quantity before building the taxable and coupon-eligible subtotals.
3. Apply a percentage coupon to eligible goods. Respect its minimum and cap. Allocate its taxable share proportionally, with any fractional cent assigned to exempt goods.
4. Physical orders qualify for free delivery at 55.00 in merchandise after discounts. Below the threshold, delivery costs 7.50 locally and 12.50 remotely. Digital-only orders have no delivery charge.
5. Local tax is 8% on taxable goods after their share of the discount, plus delivery. Remote tax is 5% on taxable goods after their share of the discount. The regional tax rates are fictional.
6. Reconcile the total from the subtotal, discount, delivery and tax.

For two kits at 19.995 each and a 15.00 exempt, coupon-ineligible digital voucher, a 10% local coupon should produce a 55.00 subtotal, 4.00 discount, 7.50 delivery, 3.48 tax, and a total of 61.98.
