
import csv
import sys
from pathlib import Path
from decimal import Decimal

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from pipelines.silver.transform_claims import (
    standardise_category,
    load_fx_rates,
    load_category_mapping,
)


def test_load_fx_rates():
    rates = load_fx_rates()

    assert rates["INR"] == Decimal("1.0")
    assert rates["USD"] == Decimal("83.0")
    assert rates["EUR"] == Decimal("90.0")
    assert rates["GBP"] == Decimal("105.0")


def test_load_category_mapping():
    mappings = load_category_mapping()

    assert mappings["hotel"] == "Hotel"
    assert mappings["restaurant"] == "Food"


def test_standardise_hotel_category():
    mappings = {"hotel": "Hotel"}

    result = standardise_category(
        "Grand Hotel",
        "Travel",
        mappings
    )

    assert result == "Hotel"


def test_standardise_restaurant_category():
    mappings = {"restaurant": "Food"}

    result = standardise_category(
        "ABC Restaurant",
        "Travel",
        mappings
    )

    assert result == "Food"


def test_unknown_merchant_keeps_original_category():
    mappings = {"hotel": "Hotel"}

    result = standardise_category(
        "Unknown Business",
        "Travel",
        mappings
    )

    assert result == "Travel"


def test_category_matching_is_case_insensitive():
    mappings = {"hotel": "Hotel"}

    result = standardise_category(
        "GRAND HOTEL",
        "Travel",
        mappings
    )

    assert result == "Hotel"
