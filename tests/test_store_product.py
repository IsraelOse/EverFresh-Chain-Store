"""Tests for scripts/build_store_product.py."""

import importlib.util
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "build_store_product", ROOT / "scripts" / "build_store_product.py"
)
bsp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bsp)

CONFIG = {
    "share_by_format": {"Full": 1.0, "Compact": 0.65, "Express": 0.40},
    "full_only": ["Alcohol (Select/Regulated Stores)"],
    "bulk_arrival_products": 50,
}


@pytest.fixture
def result():
    day = pd.Timestamp
    catalogue = pd.DataFrame(
        {
            "product_id": range(1, 103),
            "subcategory": ["Cheese"] * 101 + ["Alcohol (Select/Regulated Stores)"],
            "price_source": "hammer_primary",
            "days_observed": range(500, 398, -1),
            "first_seen": [day("2024-06-11")] * 100
            + [day("2025-09-01")]
            + [day("2024-06-11")],
            "last_seen": [day("2024-12-31")] + [day("2026-12-31")] * 101,
            "is_active": [False] + [True] * 101,
        }
    )
    stores = pd.DataFrame(
        {
            "store_id": ["F", "C", "E"],
            "format": ["Full", "Compact", "Express"],
            "opened_date": [day("2021-03-21"), day("2021-01-29"), day("2025-07-17")],
        }
    )
    return bsp.build(catalogue, stores, CONFIG)


def products(result, store):
    return set(result.loc[result["store_id"] == store, "product_id"])


def test_shares_and_nesting(result):
    assert len(products(result, "F")) == 102
    assert len(products(result, "C") - {1}) == 65
    assert len(products(result, "E")) == 40
    assert products(result, "E") < products(result, "C") < products(result, "F")


def test_listing_dates(result):
    full = result[result["store_id"] == "F"].set_index("product_id")
    assert full.loc[2, "listed_from"] == pd.Timestamp(
        "2021-03-21"
    )  # bulk day, so already on sale
    assert full.loc[101, "listed_from"] == pd.Timestamp("2025-09-01")  # a real launch
    assert full.loc[1, "listed_to"] == pd.Timestamp("2025-01-01")


def test_ended_products_never_reach_a_later_store(result):
    assert 1 not in products(result, "E")


def test_repeated_store_rows():
    stores = pd.DataFrame({"store_id": ["A", "A"], "format": ["Full", "Full"]})
    assert len(bsp.clean_stores(stores)) == 1
    with pytest.raises(ValueError):
        bsp.clean_stores(stores.assign(format=["Full", "Express"]))


def test_no_duplicates(result):
    assert not result.duplicated(["store_id", "product_id"]).any()
