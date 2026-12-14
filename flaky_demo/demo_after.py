import pytest

from bookstore.orders import Bookstore


@pytest.fixture
def shop():
    return Bookstore({"A": 5})


def test_place_order_returns_total(shop):
    assert shop.place("O1", "A", 2, 1_000) == 3_000


def test_unknown_order_cancel_leaves_stock_unchanged(shop):
    with pytest.raises(KeyError):
        shop.cancel("UNKNOWN")
    assert shop.stock == {"A": 5}
