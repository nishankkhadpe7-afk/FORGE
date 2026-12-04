from decimal import Decimal

import pytest

from cart.inventory import Inventory
from cart.models import Cart, LineItem
from cart.pricing import tax, total_with_tax


@pytest.mark.parametrize("sku,price,quantity", [("", "1", 1), (" ", "1", 1), ("a", "-1", 1), ("a", "1", 0), ("a", "1", -2)])
def test_invalid_line(sku, price, quantity):
    with pytest.raises(ValueError):
        LineItem(sku, Decimal(price), quantity)


@pytest.mark.parametrize("price,quantity,expected", [("1.25", 3, "3.75"), ("0", 2, "0"), ("2.34", 1, "2.34")])
def test_line_subtotal(price, quantity, expected):
    assert LineItem("a", Decimal(price), quantity).subtotal == Decimal(expected)


def test_empty_cart():
    assert Cart().subtotal == Decimal("0")


def test_add_lines():
    cart = Cart()
    cart.add(LineItem("a", Decimal("1.15"), 2))
    cart.add(LineItem("b", Decimal("3.20")))
    assert cart.subtotal == Decimal("5.50")


def test_remove_all_matching_lines():
    cart = Cart([LineItem("a", Decimal("1")), LineItem("b", Decimal("2")), LineItem("a", Decimal("3"))])
    cart.remove("a")
    assert [item.sku for item in cart.items] == ["b"]


def test_remove_missing_line():
    cart = Cart([LineItem("a", Decimal("1"))])
    cart.remove("missing")
    assert cart.subtotal == Decimal("1")


@pytest.mark.parametrize("subtotal,rate,expected", [("10", "0.07", "0.70"), ("1", "0.005", "0.01"), ("10", "0", "0.00"), ("0", "0.3", "0.00")])
def test_tax(subtotal, rate, expected):
    assert tax(Decimal(subtotal), Decimal(rate)) == Decimal(expected)


@pytest.mark.parametrize("subtotal,rate", [("-1", "0.2"), ("1", "-0.1"), ("1", "1.1")])
def test_invalid_tax(subtotal, rate):
    with pytest.raises(ValueError):
        tax(Decimal(subtotal), Decimal(rate))


def test_total_with_tax():
    assert total_with_tax(Decimal("10"), Decimal("0.08")) == Decimal("10.80")


def test_missing_stock():
    assert Inventory().available("a") == 0


def test_restock_accumulates():
    inventory = Inventory({"a": 2})
    inventory.restock("a", 3)
    assert inventory.available("a") == 5


def test_reserve_decrements():
    inventory = Inventory({"a": 2})
    inventory.reserve("a", 2)
    assert inventory.available("a") == 0


@pytest.mark.parametrize("quantity", [0, 3])
def test_invalid_reservation_preserves_stock(quantity):
    inventory = Inventory({"a": 2})
    with pytest.raises(ValueError):
        inventory.reserve("a", quantity)
    assert inventory.available("a") == 2
