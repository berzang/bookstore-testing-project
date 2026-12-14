import pytest

from bookstore.orders import Bookstore

SHOP = Bookstore({"A": 5})


def test_place_order_returns_total():
    assert SHOP.place("O1", "A", 2, 1_000) == 3_000


def test_unknown_order_cancel_leaves_stock_unchanged():
    with pytest.raises(KeyError):
        SHOP.cancel("UNKNOWN")
    assert SHOP.stock == {"A": 5}
