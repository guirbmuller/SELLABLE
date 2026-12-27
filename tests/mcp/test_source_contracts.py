"""Include the offline provider contracts in the default pytest suite."""
from decimal import Decimal, InvalidOperation

import pytest

from examples.check_sources import SourceContracts
from mcp_server.sources import add

__all__ = ["SourceContracts"]



def check_price(price):
    products = {}
    try:
        value = Decimal(price)
    except InvalidOperation:
        value = Decimal("NaN")
    valid = value.is_finite() and 0 < value < 10**10
    if valid:
        # Check divisibility exactly, independently of Decimal context rounding.
        numerator, denominator = value.as_integer_ratio()
        paise, remainder = divmod(numerator * 100, denominator)
        valid = remainder == 0
    if not valid:
        with pytest.raises(ValueError):
            add(products, "SKU", "Item", "Books", price, 1)
        assert not products
        return

    add(products, "SKU", "Item", "Books", price, 1)
    item = products["SKU"]
    assert item["price_paise"] == item["floor_paise"] == item["ceiling_paise"] == paise


@pytest.mark.parametrize("price", [
    "1e2", " 12.50 ", "0.01", "0.001", "0", "-0.01", "NaN", "Infinity", "sNaN",
    "9999999999.99", "10000000000", "bad", "",
])
def test_source_price_boundaries(price):
    check_price(price)


def test_generated_source_prices():
    """Run with pip install hypothesis. Fixed contract cases run with just pytest."""
    hypothesis = pytest.importorskip("hypothesis")
    from hypothesis import strategies as st

    @hypothesis.given(st.one_of(
        st.text(max_size=48),
        st.decimals(min_value="-1", max_value="10000000001", places=2).map(str),
        st.decimals(min_value="-1", max_value="10000000001", places=4).map(str),
    ))
    def property_test(price):
        check_price(price)

    property_test()
