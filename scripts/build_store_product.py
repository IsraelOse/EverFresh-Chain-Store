"""Build store_product: which store sells which product, and from when to when.

Needs the catalogue from build_product_catalogue.py and the store master.
Shares per store format are set in config/assortment.yaml.

Run from the project root:
    uv run python scripts/build_store_product.py

Output: Data/staging/product_catalogue/store_product.csv
Columns: store_id, product_id, listed_from, listed_to (exclusive, blank = current)
"""

import math
from pathlib import Path

import pandas as pd
import yaml

from everfresh_store.extract import extract_dim_store

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "Data" / "staging" / "product_catalogue"
STORES = ROOT / "Data" / "seeds" / "dim_store.xlsx"
CONFIG = ROOT / "config" / "assortment.yaml"


def clean_stores(stores: pd.DataFrame) -> pd.DataFrame:
    """Drop exact repeats of a store, and stop if one ID has two meanings."""
    unique = stores.drop_duplicates()
    if len(unique) < len(stores):
        print(
            f"Warning: {len(stores) - len(unique)} repeated store rows ignored in {STORES.name}\n"
        )
    if unique["store_id"].duplicated().any():
        raise ValueError(f"A store_id appears with different details in {STORES.name}")
    return unique


def rank_products(catalogue: pd.DataFrame) -> pd.DataFrame:
    """Rank inside each subcategory, steadiest sellers first.

    There are no real sales figures, so days on the website stand in for how
    established a product is. Active and ended products are ranked apart, so
    the shares hold for today's range as well as for the whole list.
    """
    df = catalogue.sort_values(
        ["days_observed", "product_id"], ascending=[False, True]
    ).copy()
    groups = df.groupby(["subcategory", "is_active"])
    df["rank"] = groups.cumcount() + 1
    df["group_size"] = groups["product_id"].transform("size")
    return df


def product_start(catalogue: pd.DataFrame, bulk: int) -> pd.Series:
    """Launch date, or blank where the product was already on sale before the data."""
    arrivals = catalogue.groupby(["source_vendor", "first_seen"])[
        "product_id"
    ].transform("size")
    return catalogue["first_seen"].where(arrivals < bulk)


def build(catalogue: pd.DataFrame, stores: pd.DataFrame, config: dict) -> pd.DataFrame:
    shares = config["share_by_format"]
    unknown = set(stores["format"]) - set(shares)
    if unknown:
        raise ValueError(f"No share set for store format: {sorted(unknown)}")
    df = rank_products(catalogue)
    df["start"] = product_start(df, config["bulk_arrival_products"])
    df["listed_to"] = (df["last_seen"] + pd.Timedelta(days=1)).where(~df["is_active"])
    parts = []
    for store in stores.itertuples():
        quota = df["group_size"].map(
            lambda n, share=shares[store.format]: math.ceil(n * share - 1e-9)
        )
        keep = df["rank"] <= quota
        if store.format != "Full":
            keep &= ~df["subcategory"].isin(config["full_only"])
        part = df.loc[keep, ["product_id", "start", "listed_to"]].copy()
        part["store_id"] = store.store_id
        part["listed_from"] = (
            part["start"].fillna(store.opened_date).clip(lower=store.opened_date)
        )
        # A product that ended before the store opened was never sold there.
        parts.append(
            part[part["listed_to"].isna() | (part["listed_to"] > part["listed_from"])]
        )
    result = pd.concat(parts)[["store_id", "product_id", "listed_from", "listed_to"]]
    return result.sort_values(["store_id", "product_id"]).reset_index(drop=True)


def main() -> None:
    catalogue = pd.read_csv(
        FOLDER / "product_catalogue.csv",
        parse_dates=["first_seen", "last_seen"],
        low_memory=False,
    )
    stores = clean_stores(extract_dim_store(STORES))
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    result = build(catalogue, stores, config)
    target = FOLDER / "store_product.csv"
    result.to_csv(target, index=False, encoding="utf-8-sig", date_format="%Y-%m-%d")
    current = result[result["listed_to"].isna()].groupby("store_id").size()
    active = int(catalogue["is_active"].sum())
    print(f"{'Store':<8}{'Format':<9}{'On sale now':>12}{'Share':>8}{'All time':>10}")
    for store in stores.itertuples():
        now, total = (
            current[store.store_id],
            (result["store_id"] == store.store_id).sum(),
        )
        print(
            f"{store.store_id:<8}{store.format:<9}{now:>12,}{now / active:>8.1%}{total:>10,}"
        )
    print(f"\nRows: {len(result):,}\nSaved: {target}")


if __name__ == "__main__":
    main()
