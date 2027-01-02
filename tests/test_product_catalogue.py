"""Tests for scripts/build_product_catalogue.py, on a small made-up sample."""

import importlib.util
import zipfile
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "build_product_catalogue", ROOT / "scripts" / "build_product_catalogue.py"
)
bpc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bpc)

# Same layout as the real file: text ids, compact dates, some rows without a SKU.
PRODUCTS = """id,concatted,vendor,product_name,units,brand,detail_url,sku,upc
aB1==,x,NoFrills,"Milk 2%, Bagged",4l,Neilson,,,
NoFrills200_EA,x,NoFrills,No Name Potato Chips,200g,No Name,http://b,200_EA,
Metro100,x,Metro,Bananas,1kg,,http://c,100_EA,
NoFrills100_EA,x,NoFrills,"Milk 2%, Bagged",4l,Neilson,http://a,100_EA,
dZ9==,x,NoFrills,Mystery Thing,,,http://d,,
Voila1,x,Voila,Compliments Dry Cat Food Chicken 2 kg,2kg,,http://e,1EA,
Voila2,x,Voila,Compliments Cheddar Cheese 400 g,400g,,http://f,2EA,
"""
PRICES = """nowtime,current_price,old_price,price_per_unit,other,product_id
20240801,5.89,,,,aB1==
2024-08-01 18:00:00,$5.99,,,,aB1==
20240802,5.99,,,,aB1==
20240803,4.99,5.99,,SALE,NoFrills100_EA
20241001,5.99,,,,NoFrills100_EA
20240801,2 for $5.00,,,,NoFrills200_EA
20240802,N/A,,,,NoFrills200_EA
20240801,1.00,,,,Metro100
20241001,99¢,,,,dZ9==
20240701,10.00,,,,Voila1
20241001,8.00,,,,Voila2
"""
SOURCES = {
    "primary": {"vendor": "No Frills", "rules": "config/category_rules.yaml"},
    "fill": {
        "vendor": "Voila",
        "rules": "config/category_rules_nonfood.yaml",
        "price_factor": 0.80,
        "carry_forward": True,
    },
}


@pytest.fixture
def result(tmp_path):
    source = tmp_path / "sample.zip"
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("a-product.csv", "\ufeff" + PRODUCTS)
        archive.writestr("a-raw.csv", "\ufeff" + PRICES)
    out = tmp_path / "out"
    return source, out, *bpc.run(source, out, SOURCES)


def test_one_row_per_sku_and_only_classified(result):
    _, out, catalogue, _ = result
    assert sorted(catalogue["price_source"]) == [
        "hammer_fill",
        "hammer_primary",
        "hammer_primary",
    ]
    left_out = pd.read_csv(out / "unclassified_products.csv")
    assert left_out["source_name"].tolist() == ["Mystery Thing"]
    assert catalogue["product_id"].is_unique


def test_fill_takes_non_food_only_at_scaled_price(result):
    _, _, catalogue, prices = result
    cat_food = catalogue[catalogue["price_source"] == "hammer_fill"].iloc[0]
    assert cat_food["subcategory"] == "Pet Food"
    assert cat_food["product_name"].startswith("EverFresh Dry Cat Food")
    assert (
        prices.loc[prices["product_id"] == cat_food["product_id"], "price"].item()
        == 7.99
    )


def test_fill_products_stay_on_sale_after_recording_stops(result):
    _, _, catalogue, prices = result
    cat_food = catalogue[catalogue["price_source"] == "hammer_fill"].iloc[0]
    assert cat_food["is_active"] and cat_food["price_basis"] == "carried forward"
    assert (
        prices.loc[prices["product_id"] == cat_food["product_id"], "effective_to"]
        .isna()
        .all()
    )


def test_price_periods(result):
    _, _, catalogue, prices = result
    milk = catalogue.loc[catalogue["sku"] == "100_EA", "product_id"].item()
    rows = prices[prices["product_id"] == milk]
    assert rows["price"].tolist() == [5.99, 4.99, 5.99]
    assert rows["promo_flag"].tolist() == [0, 1, 0]
    assert rows["effective_to"].isna().tolist() == [False, False, True]


def test_product_no_longer_sold_is_closed(result):
    _, _, catalogue, prices = result
    chips = catalogue[catalogue["sku"] == "200_EA"].iloc[0]
    row = prices[prices["product_id"] == chips["product_id"]].iloc[0]
    assert row["price"] == 2.50
    assert row["effective_to"] == pd.Timestamp("2024-08-02")
    assert not chips["is_active"]


def test_own_label_is_renamed(result):
    _, _, catalogue, _ = result
    chips = catalogue[catalogue["sku"] == "200_EA"].iloc[0]
    assert chips["product_name"] == "EverFresh Value Potato Chips"
    assert chips["subcategory"] == "Savoury Snacks"


def test_ids_survive_a_rerun_and_files_exist(result):
    source, out, first, _ = result
    again, _ = bpc.run(source, out, SOURCES)
    assert first["product_id"].tolist() == again["product_id"].tolist()
    assert (out / "everfresh_product_catalogue.xlsx").exists()
    assert (out / "price_history.csv").exists()


@pytest.mark.parametrize(
    "text, size, unit",
    [
        ("12x355 ml", 4260, "mL"),
        ("1.89 l", 1.89, "L"),
        ("1 ea, $0.69/1ea", 1, "each"),
        ("2 lb", 907.184, "g"),
    ],
)
def test_pack_size(text, size, unit):
    assert bpc.parse_pack(text, "") == (size, unit)


@pytest.mark.parametrize(
    "name, expected",
    [
        ("Large Grade A Eggs", "Eggs & Refrigerated Dough"),
        ("Eggplant", "Vegetables"),
        ("Creamy Peanut Butter", "Canned & Jarred Goods"),
        ("Salted Butter", "Butter & Spreads"),
        ("Butternut Squash", "Vegetables"),
        ("Salt & Vinegar Chips", "Savoury Snacks"),
        ("Red Wine Vinegar", "Oils, Vinegars & Condiments"),
        ("Root Beer", "Carbonated Soft Drinks"),
        ("Seedless Watermelon", "Fruits"),
        ("Boneless Skinless Chicken Breast", "Poultry"),
        ("Cream Of Chicken Soup", "Canned & Jarred Goods"),
        ("Chocolate Chip Cookies", "Cookies & Biscuits"),
        ("All Purpose Flour", "Spices, Baking & Mixes"),
        ("Extra Lean Ground Beef", "Beef & Veal"),
        ("Atlantic Salmon Fillet", "Seafood"),
        ("Honeycrisp Apples", "Fruits"),
        ("Orange Juice, No Pulp", "Juices & Plant Beverages"),
        ("Unsweetened Almond Beverage", "Juices & Plant Beverages"),
        ("100% Whole Wheat Bread", "Packaged & In-Store Bread"),
        ("English Muffins", "Packaged & In-Store Bread"),
        ("Blueberry Muffins", "Pastries, Cakes & Treats"),
        ("Old Cheddar Cheese", "Cheese"),
        ("Vanilla Ice Cream", "Ice Cream & Desserts"),
        ("Pepperoni Pizza", "Frozen Meals & Entrées"),
        ("Basmati Rice", "Pasta, Rice & Grains"),
        ("Dry Dog Food, Chicken", "Pet Food"),
        ("Bathroom Tissue, 12 Rolls", "Paper Products"),
        ("Honey Nut Cheerios Cereal", "Breakfast & Cereal"),
        ("2% Milk", "Milk & Cream"),
        ("Green Onions", "Vegetables"),
        ("Roma Tomatoes", "Vegetables"),
        ("Diced Tomatoes, Canned", "Canned & Jarred Goods"),
        ("Chunk Light Tuna In Water", "Canned & Jarred Goods"),
        ("Spring Water", "Water & Functional Drinks"),
        ("Orange Pekoe Tea", "Coffee & Tea"),
        ("Pork Loin Chops", "Pork"),
        ("Organic Bananas", "Organic & Specialty"),
        ("Green Beans", "Vegetables"),
        ("Strawberry Greek Yogurt", "Yogurt & Cultured"),
        # Real names that fooled the first version of the rules.
        ("Butter-Infused Stuffed Young Turkey 7-9 KG, Frozen", "Poultry"),
        ("Puppy Hollow Chocolate", "Candy & Chocolate"),
        ("Original Beer (ID required at pick-up)", "Alcohol (Select/Regulated Stores)"),
        ("Beef Broth with Red Wine", "Canned & Jarred Goods"),
        ("Mug Cake Mix, Hot Fudge Double Chocolate Brownie", "Spices, Baking & Mixes"),
        ("Peppered Anchovies In Sun Flower Oil", "Seafood"),
        ("Watermelon Sparkling Water", "Water & Functional Drinks"),
        ("Whole Breaded Popcorn Shrimp", "Seafood"),
        ("Fruity Log Rolled Sponge Cakes", "Pastries, Cakes & Treats"),
    ],
)
def test_categories(name, expected):
    schema = bpc.load_schema(bpc.SCHEMA_CSV)
    rules = bpc.load_rules(
        ROOT / "config" / "category_rules.yaml", set(schema["subcategory"])
    )
    assert bpc.classify(name, rules)[0] == expected
