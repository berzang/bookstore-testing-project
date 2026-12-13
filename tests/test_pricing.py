"""Tests for bookstore.pricing, derived from docs/test_design.md."""
import pytest

from bookstore.pricing import discount_rate, order_total, shipping_fee


FLAG_COMBINATIONS = [
    pytest.param(False, False, id="F-F"),
    pytest.param(True, False, id="T-F"),
    pytest.param(False, True, id="F-T"),
    pytest.param(True, True, id="T-T"),
]


@pytest.mark.parametrize("premium, coupon", FLAG_COMBINATIONS)
def test_discount_rate_negative_subtotal_raises(premium, coupon):
    """P1"""
    with pytest.raises(ValueError):
        discount_rate(-1, premium, coupon)


@pytest.mark.parametrize("premium, express", FLAG_COMBINATIONS)
def test_shipping_fee_negative_subtotal_raises(premium, express):
    """P1"""
    with pytest.raises(ValueError):
        shipping_fee(-1, premium, express)


def test_order_total_negative_subtotal_raises():
    """P1"""
    with pytest.raises(ValueError):
        order_total(-1, False, False, False)


@pytest.mark.parametrize(
    "subtotal, premium, coupon, expected_rate",
    [
        pytest.param(10_000, True, True, 15, id="R1"),
        pytest.param(10_000, True, False, 15, id="R2"),
        pytest.param(10_000, False, True, 5, id="R3"),
        pytest.param(10_000, False, False, 0, id="R4"),
        pytest.param(9_999, True, True, 10, id="R5"),
        pytest.param(9_999, True, False, 10, id="R6"),
        pytest.param(9_999, False, True, 5, id="R7"),
        pytest.param(9_999, False, False, 0, id="R8"),
    ],
)
def test_discount_decision_table(subtotal, premium, coupon, expected_rate):
    """D1-D5"""
    assert discount_rate(subtotal, premium, coupon) == expected_rate


@pytest.mark.parametrize(
    "subtotal, premium, coupon, expected_rate",
    [
        pytest.param(0, True, False, 10, id="BV-D2"),
        pytest.param(9_999, True, False, 10, id="BV-D3"),
        pytest.param(10_000, True, False, 15, id="BV-D4"),
        pytest.param(10_001, True, False, 15, id="BV-D5"),
        pytest.param(0, False, True, 5, id="BV-D6"),
        pytest.param(0, False, False, 0, id="BV-D7"),
    ],
)
def test_discount_boundaries(subtotal, premium, coupon, expected_rate):
    """P1, D1-D4"""
    assert discount_rate(subtotal, premium, coupon) == expected_rate


@pytest.mark.parametrize(
    "subtotal, premium, express, expected_fee",
    [
        pytest.param(15_000, True, True, 0, id="R1"),
        pytest.param(15_000, True, False, 0, id="R2"),
        pytest.param(15_000, False, True, 0, id="R3"),
        pytest.param(15_000, False, False, 0, id="R4"),
        pytest.param(14_999, True, True, 500, id="R5"),
        pytest.param(14_999, True, False, 500, id="R6"),
        pytest.param(14_999, False, True, 1_500, id="R7"),
        pytest.param(14_999, False, False, 1_000, id="R8"),
    ],
)
def test_shipping_decision_table(subtotal, premium, express, expected_fee):
    """S1-S4"""
    assert shipping_fee(subtotal, premium, express) == expected_fee


@pytest.mark.parametrize(
    "subtotal, premium, express, expected_fee",
    [
        pytest.param(0, False, False, 1_000, id="BV-S2"),
        pytest.param(14_999, False, False, 1_000, id="BV-S3"),
        pytest.param(15_000, False, False, 0, id="BV-S4"),
        pytest.param(15_001, False, False, 0, id="BV-S5"),
        pytest.param(14_999, True, False, 500, id="BV-S6"),
        pytest.param(14_999, False, True, 1_500, id="BV-S7"),
    ],
)
def test_shipping_boundaries(subtotal, premium, express, expected_fee):
    """P1, S1-S4"""
    assert shipping_fee(subtotal, premium, express) == expected_fee


@pytest.mark.parametrize(
    "subtotal, premium, coupon, express, expected_total",
    [
        pytest.param(0, False, False, False, 1_000, id="BV-T1"),
        pytest.param(9_999, True, False, False, 9_500, id="BV-T2"),
        pytest.param(10_000, True, False, False, 9_000, id="BV-T3"),
        pytest.param(10_001, True, False, False, 9_001, id="BV-T4"),
        pytest.param(999, False, True, False, 1_950, id="BV-T5"),
        pytest.param(15_000, True, False, False, 12_750, id="BV-T6"),
        pytest.param(15_000, False, True, False, 14_250, id="BV-T7"),
        pytest.param(14_999, False, False, True, 16_499, id="BV-T8"),
        pytest.param(15_000, False, False, True, 15_000, id="BV-T9"),
    ],
)
def test_order_total(subtotal, premium, coupon, express, expected_total):
    """T1-T3"""
    assert order_total(subtotal, premium, coupon, express) == expected_total
