
import pytest

from ai.tools.currency_tools import convert_to_inr


def test_convert_inr_to_inr():
    result = convert_to_inr(100, "INR")

    assert result["success"] is True
    assert result["amount_inr"] == 100.0


def test_convert_usd_to_inr():
    result = convert_to_inr(10, "USD")

    assert result["success"] is True
    assert result["amount_inr"] == 830.0
    assert result["target_currency"] == "INR"


def test_convert_eur_to_inr():
    result = convert_to_inr(10, "EUR")

    assert result["success"] is True
    assert result["amount_inr"] == 900.0


def test_convert_gbp_to_inr():
    result = convert_to_inr(10, "GBP")

    assert result["success"] is True
    assert result["amount_inr"] == 1050.0


def test_currency_is_case_insensitive():
    result = convert_to_inr(10, "usd")

    assert result["success"] is True
    assert result["original_currency"] == "USD"


def test_unsupported_currency():
    result = convert_to_inr(100, "JPY")

    assert result["success"] is False
    assert "Unsupported currency" in result["error"]


@pytest.mark.parametrize("amount", [0, -10])
def test_invalid_amount(amount):
    result = convert_to_inr(amount, "USD")

    assert result["success"] is False
    assert result["error"] == "Amount must be greater than zero."


def test_rounding_to_two_decimal_places():
    result = convert_to_inr(10.123, "INR")

    assert result["amount_inr"] == 10.12
