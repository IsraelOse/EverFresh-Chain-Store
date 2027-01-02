"""Build a real-world product and price catalogue for EverFresh.

Source: Project Hammer (https://jacobfilipp.com/hammer/), a public dataset of
Canadian grocery website prices. Food comes from No Frills and the non-food
departments from Voila (config/catalogue_sources.yaml). The script does not
contact the retailers' websites.

Steps: get the zip -> pick the vendor's products -> stream the price file in
chunks -> collapse daily prices into price periods -> assign EverFresh
subcategories by keyword -> write CSV files and one Excel workbook.

Run from the project root:
    uv run python scripts/build_product_catalogue.py
    uv run python scripts/build_product_catalogue.py --zip C:/path/hammer-5-csv.zip
    uv run python scripts/build_product_catalogue.py --refresh     (download again)

Outputs go to Data/staging/product_catalogue/, which git ignores. The dataset
states no licence, so do not commit the outputs to the public repository.
"""

import argparse
import io
import re
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
URL = "https://jacobfilipp.com/hammerdata/hammer-5-csv.zip"
RAW_ZIP = ROOT / "Data" / "raw" / "hammer" / "hammer-5-csv.zip"
OUT_DIR = ROOT / "Data" / "staging" / "product_catalogue"
SCHEMA_CSV = ROOT / "Data" / "seeds" / "everfresh_category_schema.csv"
SOURCES_YAML = ROOT / "config" / "catalogue_sources.yaml"

PRODUCT_COLS = {"id", "vendor", "product_name", "units", "brand", "sku"}
PRICE_COLS = {"nowtime", "current_price", "old_price", "product_id"}
CHUNK_ROWS = 1_000_000
MIN_PRICE = 0.10  # the source has a few 1 and 2 cent glitches
MAX_PRICE = 1_000.0
INACTIVE_AFTER_DAYS = 30
EXCEL_MAX_ROWS = 1_048_575
UNCLASSIFIED = "Unclassified"

# Retailer own-label brands -> (EverFresh tier, fictional label).
# Longer names come first so "pc organics" is not caught by "pc".
OWN_LABELS = [
    (
        r"president'?s choice|pc blue menu|pc organics|pc black label|\bpc\b",
        "EverFresh Select",
    ),
    (r"\bcompliments\b|\blongo'?s\b|\bfarm boy\b|\bsobeys\b", "EverFresh"),
    (
        r"farmer'?s market(?:tm|™)?|life brand|everyday essentials|\bjoe fresh\b",
        "EverFresh",
    ),
    (r"\bno name\b|\bnoname\b", "EverFresh Value"),
]


# ---------- get and open the source ----------
def download(url: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".part")
    request = urllib.request.Request(url, headers={"User-Agent": "everfresh-store/1.0"})
    print(f"Downloading {url}")
    with urllib.request.urlopen(request, timeout=60) as response:
        total = int(response.headers.get("Content-Length") or 0)
        done = 0
        with partial.open("wb") as handle:
            while block := response.read(8 * 1024 * 1024):
                handle.write(block)
                done += len(block)
                size = f" of {total / 1e6:,.0f}" if total else ""
                print(f"\r  {done / 1e6:,.0f}{size} MB", end="", flush=True)
    print()
    if total and done != total:
        raise OSError(f"Download stopped early ({done} of {total} bytes). Run again.")
    shutil.move(partial, target)


def find_members(archive: zipfile.ZipFile) -> tuple[str, str]:
    """Find the product and price files by their headers, not their names."""
    products = prices = None
    seen = {}
    for name in archive.namelist():
        if not name.lower().endswith(".csv"):
            continue
        with archive.open(name) as handle:
            line = io.TextIOWrapper(handle, encoding="utf-8-sig").readline()
        header = {col.strip().strip('"').lower() for col in line.split(",")}
        seen[name] = sorted(header)
        if PRODUCT_COLS <= header:
            products = name
        elif PRICE_COLS <= header:
            prices = name
    if not products or not prices:
        raise ValueError(
            f"Could not find the product and price files. Headers seen: {seen}"
        )
    return products, prices


def read_csv(archive: zipfile.ZipFile, member: str, wanted: list[str], **options):
    return pd.read_csv(
        archive.open(member),
        encoding="utf-8-sig",
        dtype="string",
        usecols=lambda col: col.strip().lower() in wanted,
        on_bad_lines="warn",
        **options,
    )


# ---------- products ----------
def squash(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(text).lower())


def load_products(archive: zipfile.ZipFile, member: str, vendor: str) -> pd.DataFrame:
    cols = [
        "id",
        "vendor",
        "product_name",
        "units",
        "brand",
        "detail_url",
        "sku",
        "upc",
    ]
    df = read_csv(archive, member, cols)
    df.columns = df.columns.str.strip().str.lower()
    vendors = sorted(df["vendor"].dropna().unique())
    df = df[df["vendor"].fillna("").map(squash) == squash(vendor)].copy()
    if df.empty:
        raise ValueError(
            f"No products for vendor '{vendor}'. Vendors in the file: {vendors}"
        )
    for col in cols:
        if col not in df:
            df[col] = pd.NA
        df[col] = df[col].str.strip().replace("", pd.NA)
    df = df.dropna(subset=["id", "product_name"])
    # The dataset's id is a text code that is not stable over time, so products
    # are keyed on SKU. Early rows have no SKU: give them the SKU of the product
    # with the same name and size if there is exactly one, else key on the name.
    name = df["product_name"].str.lower() + "|" + df["units"].fillna("").str.lower()
    with_sku = df["sku"].notna()
    pairs = pd.DataFrame(
        {"name": name[with_sku], "sku": df.loc[with_sku, "sku"]}
    ).drop_duplicates()
    single = pairs.drop_duplicates("name", keep=False).set_index("name")["sku"]
    sku = df["sku"].fillna(name.map(single))
    df["sku"] = sku
    df["source_key"] = ("sku:" + sku).fillna("name:" + name)
    df["source_vendor"] = vendor
    return df.drop_duplicates("id").reset_index(drop=True)


def known_brands(archive: zipfile.ZipFile, member: str) -> dict[str, str]:
    """Brand names used anywhere in the dataset, keyed by their lower-case form."""
    brands = read_csv(archive, member, ["brand"]).iloc[:, 0].dropna().str.strip()
    counts = brands[brands.str.len() > 2].value_counts()
    return {brand.lower(): brand for brand in reversed(counts.index)}


def split_brand(name: str, brands: dict[str, str]) -> tuple[str | None, str]:
    """Voila puts the brand at the front of the name: take the longest known match."""
    words = name.replace("’", "'").split()
    for size in range(min(4, len(words) - 1), 0, -1):
        brand = brands.get(" ".join(words[:size]).lower())
        if brand:
            return brand, " ".join(words[size:])
    return None, name


def load_fill_products(archive, member: str, fill: dict, rules) -> pd.DataFrame:
    """Products of the fill vendor that match one of the non-food rules."""
    df = load_products(archive, member, fill["vendor"])
    df["source_key"] = squash(fill["vendor"]) + "|" + df["source_key"]
    df = df[
        [classify(name, rules)[0] != UNCLASSIFIED for name in df["product_name"]]
    ].copy()
    brands = known_brands(archive, member)
    brands |= {brand.lower(): brand for brand in fill.get("brands", [])}
    found = [split_brand(name, brands)[0] for name in df["product_name"]]
    df["brand"] = df["brand"].fillna(pd.Series(found, index=df.index, dtype="string"))
    return df


def scale_price(price: pd.Series, factor: float) -> pd.Series:
    """Scale to another chain's price level and keep a shelf-style ending (x.x9)."""
    return (
        (((price * factor - 0.09) * 10).round() / 10 + 0.09).round(2).clip(lower=0.19)
    )


# ---------- prices ----------
def parse_price(series: pd.Series) -> pd.Series:
    """Turn '$3.99', '2 for $5.00', '2/$5' or '99¢' into a price for one unit."""
    text = series.astype("string").str.replace(",", "", regex=False).str.lower()
    multi = text.str.extract(r"(\d+)\s*(?:for|/)\s*\$\s*(\d+(?:\.\d+)?)")
    bundle = pd.to_numeric(multi[1]) / pd.to_numeric(multi[0]).replace(0, pd.NA)
    cents = pd.to_numeric(text.str.extract(r"(\d+(?:\.\d+)?)\s*¢")[0]) / 100
    dollars = pd.to_numeric(text.str.extract(r"(\d+(?:\.\d+)?|\.\d+)")[0])
    price = bundle.fillna(cents).fillna(dollars).astype("Float64")
    price = price.where((price >= MIN_PRICE) & (price <= MAX_PRICE))
    return price.astype("float64").round(2)


def parse_unique(series: pd.Series, parser) -> pd.Series:
    """Parse each distinct text once. Prices and dates repeat a lot, so this is fast."""
    distinct = pd.Series(series.dropna().unique(), dtype="string")
    return series.map(dict(zip(distinct, parser(distinct))))


def parse_time(series: pd.Series) -> pd.Series:
    """Read '20240622' and '2024-06-22 09:00:00' style timestamps."""
    compact = pd.to_datetime(series, format="%Y%m%d", errors="coerce")
    return compact.fillna(pd.to_datetime(series, format="mixed", errors="coerce"))


def load_daily_prices(archive, member: str, products: pd.DataFrame):
    """Stream the price file. Keep one row per product and day (the last seen)."""
    cols = ["nowtime", "current_price", "old_price", "other", "product_id"]
    row_of_id = pd.Series(range(len(products)), index=products["id"])
    parts, unparsed, read, kept = [], pd.Series(dtype="int64"), 0, 0
    for chunk in read_csv(archive, member, cols, chunksize=CHUNK_ROWS):
        chunk.columns = chunk.columns.str.strip().str.lower()
        read += len(chunk)
        row = chunk["product_id"].map(row_of_id)
        chunk, row = chunk[row.notna()], row.dropna().astype("int32")
        if not chunk.empty:
            other = (
                chunk["other"]
                if "other" in chunk
                else pd.Series(pd.NA, chunk.index, "string")
            )
            old = parse_unique(chunk["old_price"], parse_price).astype("float64")
            part = pd.DataFrame(
                {
                    "row": row,
                    "ts": pd.to_datetime(parse_unique(chunk["nowtime"], parse_time)),
                    "price": parse_unique(chunk["current_price"], parse_price).astype(
                        "float64"
                    ),
                }
            )
            part["promo"] = (old > part["price"]) | other.str.contains(
                r"\bsale\b", case=False, na=False
            ).astype(bool)
            part["regular"] = old.where(old > part["price"], part["price"])
            bad = chunk.loc[part["price"].isna(), "current_price"].fillna("(blank)")
            unparsed = unparsed.add(bad.value_counts().astype("int64"), fill_value=0)
            part = part.dropna(subset=["ts", "price"])
            kept += len(part)
            parts.append(part)
        print(f"\r  {read:,} price rows read, {kept:,} kept", end="", flush=True)
    print()
    if not kept:
        raise ValueError("No usable prices were found for this vendor.")
    daily = pd.concat(parts, ignore_index=True)
    daily["code"] = products["code"].to_numpy()[daily["row"]]
    daily = daily.sort_values(["code", "ts"], kind="stable")
    daily["date"] = daily["ts"].dt.normalize()
    daily = daily.drop_duplicates(["code", "date"], keep="last").drop(columns="ts")
    return daily.reset_index(drop=True), unparsed.sort_values(ascending=False)


def build_price_periods(daily: pd.DataFrame, keep_open: set[int]) -> pd.DataFrame:
    """Collapse daily prices into periods. effective_to is exclusive; blank = current.

    Products in keep_open stay current, because recording stopped, not the product.
    """
    previous = daily.groupby("code")[["price", "promo"]].shift()
    first = daily["code"].ne(daily["code"].shift())
    changed = (
        first
        | daily["price"].ne(previous["price"])
        | daily["promo"].ne(previous["promo"])
    )
    periods = daily[changed].rename(columns={"date": "effective_from"}).copy()
    periods["effective_to"] = periods.groupby("code")["effective_from"].shift(-1)
    # A product not seen lately has probably left the shelf: close its last period.
    last_seen = daily.groupby("code")["date"].max()
    cutoff = daily["date"].max() - pd.Timedelta(days=INACTIVE_AFTER_DAYS)
    ended = periods["code"].map(last_seen)
    close = (
        periods["effective_to"].isna()
        & (ended < cutoff)
        & ~periods["code"].isin(keep_open)
    )
    periods.loc[close, "effective_to"] = ended[close] + pd.Timedelta(days=1)
    return periods


# ---------- product attributes ----------
TO_BASE = {
    "g": ("g", 1),
    "gr": ("g", 1),
    "kg": ("kg", 1),
    "ml": ("mL", 1),
    "l": ("L", 1),
    "lb": ("g", 453.592),
    "lbs": ("g", 453.592),
    "oz": ("g", 28.3495),
    "ea": ("each", 1),
    "each": ("each", 1),
    "count": ("each", 1),
    "ct": ("each", 1),
    "pack": ("each", 1),
    "pk": ("each", 1),
    "un": ("each", 1),
    "units": ("each", 1),
}
SIZE = re.compile(
    r"(?:(\d+)\s*[x×]\s*)?(\d+(?:\.\d+)?)\s*(kg|g|gr|ml|l|lbs?|oz|ea|each|count|ct|pack|pk|un|units)\b"
)


def parse_pack(units, name) -> tuple[float | None, str | None]:
    for text in (units, name):
        if pd.isna(text):
            continue
        match = SIZE.search(str(text).lower().replace(",", ""))
        if match:
            unit, factor = TO_BASE[match[3]]
            size = round(int(match[1] or 1) * float(match[2]) * factor, 3)
            if size > 0:
                return size, unit
    return None, None


def relabel(name, brand) -> tuple[str, str, str]:
    """Swap the retailer's own-label brands for fictional EverFresh labels."""
    brand = "" if pd.isna(brand) else str(brand)
    both = f"{brand} {name}"
    for pattern, label in OWN_LABELS:
        if re.search(pattern, both, flags=re.IGNORECASE):
            clean = re.sub(pattern, "", str(name), flags=re.IGNORECASE)
            clean = re.sub(r"\s+", " ", re.sub(r"[®™]", "", clean)).strip(" ,-")
            return f"{label} {clean}".strip(), label, label
    return str(name), brand or "Unbranded", "National brand" if brand else "Unbranded"


# ---------- categories ----------
def load_rules(path: Path, valid: set[str]):
    def compile_words(words):
        body = "|".join(
            re.escape(str(w).lower()) for w in sorted(words, key=len, reverse=True)
        )
        return re.compile(rf"(?<![\w])(?:{body})(?:s|es)?(?![\w])")

    rules = []
    for rule in yaml.safe_load(path.read_text(encoding="utf-8")):
        if rule["subcategory"] not in valid:
            raise ValueError(f"Rule for unknown subcategory: {rule['subcategory']}")
        block = compile_words(rule["not"]) if rule.get("not") else None
        rules.append((rule["subcategory"], compile_words(rule["any"]), block))
    return rules


def classify(name: str, rules) -> tuple[str, str]:
    text = str(name).lower().replace("’", "'")
    for subcategory, include, block in rules:
        if (hit := include.search(text)) and not (block and block.search(text)):
            return subcategory, hit[0]
    return UNCLASSIFIED, ""


def assign_product_ids(keys: pd.Series, previous_csv: Path) -> pd.Series:
    """Keep IDs from the last run, so a product_id never changes meaning."""
    known = {}
    if previous_csv.exists():
        old = pd.read_csv(previous_csv, usecols=["product_id", "source_key"])
        known = dict(zip(old["source_key"], old["product_id"]))
    next_id = max(known.values(), default=0) + 1
    for key in sorted(set(keys) - set(known)):
        known[key] = next_id
        next_id += 1
    pd.DataFrame({"product_id": known.values(), "source_key": known.keys()}).to_csv(
        previous_csv, index=False, encoding="utf-8-sig"
    )
    return keys.map(known).astype("int64")


PRICE_SOURCES = {"primary": "hammer_primary", "fill": "hammer_fill"}


def build_catalogue(
    products, daily, rules_by_vendor, schema, id_file: Path, labels, carried=None
) -> pd.DataFrame:
    """One row per product, using its most recent name and size."""
    grouped = daily.groupby("code")
    latest = products.iloc[grouped["row"].last()].set_index("code")
    stats = pd.DataFrame(
        {
            "latest_price": grouped["price"].last(),
            "latest_regular_price": grouped["regular"].last(),
            "median_price": grouped["price"].median().round(2),
            "min_price": grouped["price"].min(),
            "max_price": grouped["price"].max(),
            "promo_share": grouped["promo"].mean().round(3),
            "days_observed": grouped.size(),
            "first_seen": grouped["date"].min(),
            "last_seen": grouped["date"].max(),
        }
    )
    df = latest.join(stats, how="inner")
    cutoff = daily["date"].max() - pd.Timedelta(days=INACTIVE_AFTER_DAYS)
    seen_lately = df["last_seen"] >= cutoff
    carry = df["source_vendor"].eq(carried) & ~seen_lately
    df["is_active"] = seen_lately | carry
    df["price_basis"] = carry.map({True: "carried forward", False: "observed"})
    df[["subcategory", "matched_word"]] = [
        classify(n, rules_by_vendor[v])
        for n, v in zip(df["product_name"], df["source_vendor"])
    ]
    df[["pack_size", "pack_unit"]] = [
        parse_pack(u, n) for u, n in zip(df["units"], df["product_name"])
    ]
    df = df.rename(columns={"product_name": "source_name", "brand": "source_brand"})
    df[["product_name", "brand", "private_label_tier"]] = [
        relabel(n, b) for n, b in zip(df["source_name"], df["source_brand"])
    ]
    df["product_id"] = assign_product_ids(df["source_key"], id_file)
    wanted = [
        "subcategory",
        "subcategory_id",
        "department",
        "perishability",
        "taxability_canada",
    ]
    df = df.reset_index().merge(schema[wanted], on="subcategory", how="left")
    df["department"] = df["department"].fillna(UNCLASSIFIED)
    df["price_source"] = df["source_vendor"].map(labels)
    order = [
        "product_id",
        "product_name",
        "brand",
        "private_label_tier",
        "department",
        "subcategory_id",
        "subcategory",
        "pack_size",
        "pack_unit",
        "perishability",
        "taxability_canada",
        "latest_price",
        "latest_regular_price",
        "median_price",
        "min_price",
        "max_price",
        "promo_share",
        "days_observed",
        "first_seen",
        "last_seen",
        "is_active",
        "price_basis",
        "matched_word",
        "price_source",
        "source_name",
        "source_brand",
        "units",
        "sku",
        "upc",
        "detail_url",
        "source_key",
        "code",
    ]
    return df[order].sort_values("product_id").reset_index(drop=True)


def load_schema(path: Path) -> pd.DataFrame:
    schema = pd.read_csv(path, encoding="utf-8-sig")
    if "subcategory_id" not in schema:
        schema.insert(0, "subcategory_id", range(1, len(schema) + 1))
    return schema


# ---------- output ----------
def write_outputs(
    catalogue, prices, unparsed, review, out_dir, sources, source: str
) -> Path:
    fill = sources.get("fill")
    catalogue.to_csv(
        out_dir / "product_catalogue.csv", index=False, encoding="utf-8-sig"
    )
    prices.to_csv(out_dir / "price_history.csv", index=False, encoding="utf-8-sig")
    summary = (
        catalogue.groupby(["department", "subcategory"])
        .agg(
            products=("product_id", "size"),
            active=("is_active", "sum"),
            median_price=("median_price", "median"),
            avg_promo_share=("promo_share", "mean"),
        )
        .round(2)
        .reset_index()
    )
    summary.to_csv(out_dir / "category_summary.csv", index=False, encoding="utf-8-sig")
    review.to_csv(
        out_dir / "unclassified_products.csv", index=False, encoding="utf-8-sig"
    )
    about = pd.DataFrame(
        [
            ("Source", "Project Hammer, https://jacobfilipp.com/hammer/"),
            ("File used", source),
            ("Food prices from", sources["primary"]["vendor"]),
            (
                "Non-food prices from",
                f"{fill['vendor']}, multiplied by {fill['price_factor']}"
                if fill
                else "none",
            ),
            (
                "Dates covered",
                f"{catalogue.first_seen.min():%Y-%m-%d} to {catalogue.last_seen.max():%Y-%m-%d}",
            ),
            ("Products", len(catalogue)),
            ("Price periods", len(prices)),
            ("Left out, no category", len(review)),
            (
                "Price location",
                "Prices for one Toronto neighbourhood, not your stores' towns",
            ),
            (
                "Early data",
                "Before 11 June 2024 only about 300 products were collected",
            ),
            (
                "price_basis",
                "'carried forward' = recording stopped (non-food, March 2025), last price kept",
            ),
            (
                "UPC",
                "UPCs are fuzzy matched at source and can be wrong. Use product_id or sku",
            ),
            (
                "Categories",
                "Assigned by keyword rules (config/category_rules*.yaml), not by the retailer",
            ),
            (
                "effective_to",
                "First day the price no longer applies. Blank means current",
            ),
            (
                "Use",
                "The source states no licence. Keep this file out of the public repository",
            ),
        ],
        columns=["Item", "Detail"],
    )
    book = out_dir / "everfresh_product_catalogue.xlsx"
    sheets = {
        "about": about,
        "products": catalogue,
        "category_summary": summary,
        "price_history": prices.head(EXCEL_MAX_ROWS),
        "unclassified": review,
        "unreadable_prices": unparsed.head(200)
        .rename_axis("text")
        .reset_index(name="rows"),
    }
    with pd.ExcelWriter(
        book, engine="openpyxl", date_format="yyyy-mm-dd", datetime_format="yyyy-mm-dd"
    ) as writer:
        for name, frame in sheets.items():
            frame.to_excel(writer, sheet_name=name, index=False)
            sheet = writer.sheets[name]
            sheet.freeze_panes = "A2"
            sheet.auto_filter.ref = sheet.dimensions
            for cells in sheet.iter_cols(min_row=1, max_row=min(sheet.max_row, 50)):
                width = max(len(str(c.value)) for c in cells if c.value is not None)
                sheet.column_dimensions[cells[0].column_letter].width = min(
                    width + 3, 60
                )
    if len(prices) > EXCEL_MAX_ROWS:
        print(
            "  Note: price_history is longer than an Excel sheet. The CSV has every row."
        )
    return book


def run(zip_path: Path, out_dir: Path, sources: dict, schema_csv=SCHEMA_CSV):
    out_dir.mkdir(parents=True, exist_ok=True)
    schema = load_schema(schema_csv)
    valid = set(schema["subcategory"])
    rules = {
        s["vendor"]: load_rules(ROOT / s["rules"], valid) for s in sources.values()
    }
    primary, fill = sources["primary"]["vendor"], sources.get("fill")
    with zipfile.ZipFile(zip_path) as archive:
        product_file, price_file = find_members(archive)
        print(f"Reading {product_file}")
        products = load_products(archive, product_file, primary)
        if fill:
            extra = load_fill_products(
                archive, product_file, fill, rules[fill["vendor"]]
            )
            products = pd.concat([products, extra], ignore_index=True)
        products["code"] = products["source_key"].factorize()[0]
        print(f"Reading {price_file}")
        daily, unparsed = load_daily_prices(archive, price_file, products)
    if fill:
        scaled = products["source_vendor"].eq(fill["vendor"]).to_numpy()[daily["row"]]
        for col in ("price", "regular"):
            daily.loc[scaled, col] = scale_price(
                daily.loc[scaled, col], fill["price_factor"]
            )
    print("Building the catalogue")
    labels = {source["vendor"]: PRICE_SOURCES[key] for key, source in sources.items()}
    carried = fill["vendor"] if fill and fill.get("carry_forward") else None
    everything = build_catalogue(
        products, daily, rules, schema, out_dir / "product_id_map.csv", labels, carried
    )
    keep_open = set(
        everything.loc[everything["price_basis"] == "carried forward", "code"]
    )
    missed = everything["subcategory"] == UNCLASSIFIED
    review = everything.loc[
        missed,
        [
            "product_id",
            "source_name",
            "source_brand",
            "units",
            "latest_price",
            "is_active",
        ],
    ]
    catalogue = everything[~missed].reset_index(drop=True)
    periods = build_price_periods(daily, keep_open)
    periods["product_id"] = periods["code"].map(
        catalogue.set_index("code")["product_id"]
    )
    prices = (
        periods.dropna(subset=["product_id"])
        .rename(columns={"promo": "promo_flag", "regular": "regular_price"})
        .astype({"promo_flag": "int8", "product_id": "int64"})[
            [
                "product_id",
                "price",
                "regular_price",
                "promo_flag",
                "effective_from",
                "effective_to",
            ]
        ]
        .sort_values(["product_id", "effective_from"])
        .reset_index(drop=True)
    )
    catalogue = catalogue.drop(columns="code")
    print("Writing files (the Excel workbook is the slow part)")
    book = write_outputs(
        catalogue, prices, unparsed, review, out_dir, sources, zip_path.name
    )
    print(
        f"\nProducts:       {len(catalogue):,} ({catalogue['is_active'].sum():,} active)"
    )
    for label, count in catalogue["price_source"].value_counts().items():
        print(f"  {label + ':':<16}{count:,}")
    print(f"Price periods:  {len(prices):,}")
    print(f"Left out:       {len(review):,} with no category")
    print(f"Unread prices:  {int(unparsed.sum()):,} rows")
    print(f"Saved in:       {out_dir}\nWorkbook:       {book.name}")
    return catalogue, prices


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build the EverFresh product catalogue."
    )
    parser.add_argument("--zip", type=Path, help="use a zip you already downloaded")
    parser.add_argument("--out", type=Path, default=OUT_DIR)
    parser.add_argument("--refresh", action="store_true", help="download the zip again")
    args = parser.parse_args()
    try:
        zip_path = args.zip or RAW_ZIP
        if args.zip is None and (args.refresh or not RAW_ZIP.exists()):
            download(URL, RAW_ZIP)
        sources = yaml.safe_load(SOURCES_YAML.read_text(encoding="utf-8"))
        run(zip_path, args.out, sources)
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        print(f"\nStopped: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
