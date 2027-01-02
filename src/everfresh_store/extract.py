"""Stage 1, extract: read the store master workbook into a typed DataFrame.

The workbook is Data/seeds/dim_store.xlsx, sheet "dim_store" (set in the config).
Only the columns below are carried forward. Any other column in the sheet,
such as an old ID column, is ignored.
"""

from pathlib import Path

import pandas as pd

DIM_STORE_COLUMNS = [
    "store_id",
    "store_name",
    "town",
    "format",
    "opened_date",
    "latitude",
    "longitude",
    "sq_ft",
]


# Header spellings that mean the same column
COLUMN_ALIASES = {
    "store_sq_ft": "sq_ft",
    "square_feet": "sq_ft",
    "open_date": "opened_date",
    "store_type": "format",
    "store_category": "format",
}


def _clean_header(name) -> str:
    key = "_".join(str(name).strip().lower().split())
    return COLUMN_ALIASES.get(key, key)


def extract_dim_store(workbook: Path, sheet: str = "dim_store") -> pd.DataFrame:
    if not workbook.exists():
        raise FileNotFoundError(f"Store master not found: {workbook}")
    df = pd.read_excel(
        workbook, sheet_name=sheet, dtype={"store_id": "string"}, engine="openpyxl"
    )
    df = df.rename(columns=_clean_header).dropna(how="all")
    missing = set(DIM_STORE_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(
            f"{workbook.name} [{sheet}] is missing columns: {sorted(missing)}"
        )
    df = df[DIM_STORE_COLUMNS].copy()
    df["store_id"] = df["store_id"].str.strip()
    df["opened_date"] = pd.to_datetime(df["opened_date"])
    df["sq_ft"] = pd.to_numeric(df["sq_ft"]).astype("int64")
    return df.reset_index(drop=True)
