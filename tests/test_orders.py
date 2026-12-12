"""Tests for bookstore.orders.Bookstore, derived from docs/test_design.md."""
import copy

import pytest

from bookstore.orders import Bookstore


@pytest.fixture
def shop():
    return Bookstore({"A": 5})


@pytest.fixture
def placed(shop):
    shop.place("O1", "A", 2, 1_000)
    return shop


def snapshot(store):
    return copy.deepcopy(store.stock), copy.deepcopy(store.orders)


@pytest.mark.parametrize(
    "quantity",
    [
        pytest.param(-1, id="BV-Q1"),
        pytest.param(0, id="BV-Q2"),
        pytest.param(6, id="BV-Q6"),
    ],
)
def test_invalid_quantity_rejected_without_side_effects(shop, quantity):
    """O3, O5, O6"""
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place("O1", "A", quantity, 1_000)
    assert snapshot(shop) == before


@pytest.mark.parametrize(
    "quantity, stock_after",
    [
        pytest.param(1, 4, id="BV-Q3"),
        pytest.param(4, 1, id="BV-Q4"),
        pytest.param(5, 0, id="BV-Q5"),
    ],
)
def test_valid_quantity_places_order(shop, quantity, stock_after):
    """O3, O5, O7"""
    shop.place("O1", "A", quantity, 1_000)
    assert shop.stock["A"] == stock_after
    assert shop.orders["O1"]["quantity"] == quantity
    assert shop.orders["O1"]["status"] == "PLACED"


def test_order_with_zero_stock_rejected():
    """BV-Q7: O5, O6"""
    store = Bookstore({"A": 0})
    with pytest.raises(ValueError):
        store.place("O1", "A", 1, 1_000)
    assert store.stock == {"A": 0}
    assert store.orders == {}


@pytest.mark.parametrize(
    "unit_price",
    [
        pytest.param(-1, id="BV-U1"),
        pytest.param(0, id="BV-U2"),
    ],
)
def test_invalid_unit_price_rejected_without_side_effects(shop, unit_price):
    """O4, O6"""
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place("O1", "A", 1, unit_price)
    assert snapshot(shop) == before


def test_minimum_unit_price_accepted(shop):
    """BV-U3: O4, O7"""
    total = shop.place("O1", "A", 1, 1)
    assert total == 1_001
    assert shop.orders["O1"]["total"] == 1_001
    assert shop.stock["A"] == 4


def test_unknown_sku_rejected_without_side_effects(shop):
    """EP-O-I2: O2, O6"""
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place("O1", "Z", 1, 1_000)
    assert snapshot(shop) == before


def test_duplicate_order_id_rejected_without_side_effects(placed):
    """EP-O-I1: O1, O6"""
    before = snapshot(placed)
    with pytest.raises(ValueError):
        placed.place("O1", "A", 1, 500)
    assert snapshot(placed) == before


@pytest.mark.parametrize(
    "quantity, unit_price, premium, coupon, express, expected_total",
    [
        pytest.param(2, 1_000, False, False, False, 3_000, id="standard"),
        pytest.param(2, 2_000, True, False, False, 4_100, id="premium"),
        pytest.param(1, 3_000, False, True, True, 4_350, id="coupon-express"),
    ],
)
def test_successful_order_stores_total(shop, quantity, unit_price, premium,
                                       coupon, express, expected_total):
    """O7"""
    total = shop.place("O1", "A", quantity, unit_price,
                       premium=premium, coupon=coupon, express=express)
    assert total == expected_total
    order = shop.orders["O1"]
    assert order["total"] == expected_total
    assert order["sku"] == "A"
    assert order["quantity"] == quantity
    assert order["status"] == "PLACED"
    assert shop.stock["A"] == 5 - quantity


def test_st01_place_valid_from_none(shop):
    """ST-01: O7"""
    shop.place("O1", "A", 2, 1_000)
    assert shop.orders["O1"]["status"] == "PLACED"
    assert shop.stock["A"] == 3


def test_st02_place_invalid_from_none(shop):
    """ST-02: O6"""
    with pytest.raises(ValueError):
        shop.place("O1", "A", 0, 1_000)
    assert "O1" not in shop.orders
    assert shop.stock["A"] == 5


@pytest.mark.parametrize(
    "event",
    [
        pytest.param("ship", id="ST-03"),
        pytest.param("cancel", id="ST-04"),
    ],
)
def test_unknown_order_id_raises_key_error(shop, event):
    """L5"""
    before = snapshot(shop)
    with pytest.raises(KeyError):
        getattr(shop, event)("UNKNOWN")
    assert snapshot(shop) == before


def test_st05_ship_placed_order(placed):
    """ST-05: L1, L2"""
    placed.ship("O1")
    assert placed.orders["O1"]["status"] == "SHIPPED"
    assert placed.stock["A"] == 3


def test_st06_cancel_placed_order(placed):
    """ST-06: L1, L3"""
    placed.cancel("O1")
    assert placed.orders["O1"]["status"] == "CANCELLED"
    assert placed.stock["A"] == 5


@pytest.mark.parametrize(
    "setup_event, event, expected_state, expected_stock",
    [
        pytest.param(None, "place", "PLACED", 3, id="ST-07"),
        pytest.param("ship", "ship", "SHIPPED", 3, id="ST-08"),
        pytest.param("ship", "cancel", "SHIPPED", 3, id="ST-09"),
        pytest.param("ship", "place", "SHIPPED", 3, id="ST-10"),
        pytest.param("cancel", "ship", "CANCELLED", 5, id="ST-11"),
        pytest.param("cancel", "cancel", "CANCELLED", 5, id="ST-12"),
        pytest.param("cancel", "place", "CANCELLED", 5, id="ST-13"),
    ],
)
def test_invalid_transition_from_existing_order(placed, setup_event, event,
                                                expected_state, expected_stock):
    """L1, L3, L4, O1, O6"""
    if setup_event is not None:
        getattr(placed, setup_event)("O1")
    before = snapshot(placed)

    with pytest.raises(ValueError):
        if event == "place":
            placed.place("O1", "A", 1, 1_000)
        else:
            getattr(placed, event)("O1")

    assert placed.orders["O1"]["status"] == expected_state
    assert placed.stock["A"] == expected_stock
    assert snapshot(placed) == before
