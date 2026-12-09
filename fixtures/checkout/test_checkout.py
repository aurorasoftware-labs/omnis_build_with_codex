from checkout import total_price


def test_percentage_discount():
    assert total_price([120.0, 80.0], 10) == 180.0


def test_no_discount():
    assert total_price([120.0, 80.0], 0) == 200.0


def test_empty_basket_stays_zero():
    assert total_price([], 10) == 0.0


def test_full_discount():
    assert total_price([120.0, 80.0], 100) == 0.0
