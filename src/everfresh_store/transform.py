"""Stage 3, transform: build the staging and mart tables.

Grain of the core fact is one row per store per calendar day it was open,
so later tables (weather, promotions, actual POS) can join on store_id + date.
"""

import pandas as pd


def stg_store(dim: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Store master enriched with the format drivers from config."""
    drivers = pd.DataFrame.from_dict(cfg["formats"], orient="index").reset_index(
        names="format"
    )
    out = dim.merge(
        drivers[["format", "basket_cad", "baskets_per_day"]],
        on="format",
        how="left",
        validate="m:1",
    )
    return out


def fct_store_daily_revenue(
    stg: pd.DataFrame,
    cfg: dict,
    basket_mult: float = 1.0,
    traffic_mult: float = 1.0,
    years: list[int] | None = None,
) -> pd.DataFrame:
    years = years or cfg["history_years"]
    calendar = pd.DataFrame(
        {"date": pd.date_range(f"{min(years)}-01-01", f"{max(years)}-12-31", freq="D")}
    )
    calendar = calendar[calendar["date"].dt.year.isin(years)]
    df = stg.merge(calendar, how="cross")
    df = df[df["date"] >= df["opened_date"]].copy()
    df["basket_cad"] = df["basket_cad"] * basket_mult
    df["baskets"] = df["baskets_per_day"] * traffic_mult
    df["revenue_cad"] = df["basket_cad"] * df["baskets"]
    df["fiscal_year"] = df["date"].dt.year
    return df[
        [
            "store_id",
            "date",
            "fiscal_year",
            "format",
            "basket_cad",
            "baskets",
            "revenue_cad",
        ]
    ].reset_index(drop=True)


def mart_revenue_by_store_year(fct: pd.DataFrame) -> pd.DataFrame:
    return fct.groupby(["fiscal_year", "store_id", "format"], as_index=False).agg(
        days_open=("date", "count"),
        baskets=("baskets", "sum"),
        revenue_cad=("revenue_cad", "sum"),
    )


def mart_revenue_by_year(fct: pd.DataFrame) -> pd.DataFrame:
    return fct.groupby("fiscal_year", as_index=False).agg(
        stores_open=("store_id", "nunique"),
        store_days=("date", "count"),
        baskets=("baskets", "sum"),
        revenue_cad=("revenue_cad", "sum"),
    )


def mart_format_buildup(
    stg: pd.DataFrame, fct: pd.DataFrame, cfg: dict
) -> pd.DataFrame:
    """The arithmetic table the sponsor sees: basket x baskets/day x days x stores."""
    year = cfg["headline_year"]
    days = len(pd.date_range(f"{year}-01-01", f"{year}-12-31"))
    rows = []
    for name, f in cfg["formats"].items():
        in_fmt = stg["format"] == name
        stores = int(in_fmt.sum())
        fmt_sqft = int(stg.loc[in_fmt, "sq_ft"].sum())
        per_day = f["basket_cad"] * f["baskets_per_day"]
        per_year = per_day * days
        rows.append(
            {
                "format": name,
                "stores": stores,
                "basket_cad": f["basket_cad"],
                "baskets_per_day": f["baskets_per_day"],
                "revenue_per_store_day": per_day,
                "days": days,
                "revenue_per_store_year": per_year,
                "format_revenue": per_year * stores,
                "sq_ft": fmt_sqft / stores if stores else 0,
                "sales_per_sq_ft": per_year * stores / fmt_sqft if fmt_sqft else 0,
            }
        )
    out = pd.DataFrame(rows)
    fact_total = fct.loc[fct["fiscal_year"] == year, "revenue_cad"].sum()
    if abs(out["format_revenue"].sum() - fact_total) > 0.01:
        raise AssertionError(
            f"Build-up {out['format_revenue'].sum():,.2f} does not tie to fact {fact_total:,.2f}"
        )
    return out


def mart_dc_centroid(
    stg: pd.DataFrame, by_store_year: pd.DataFrame, cfg: dict
) -> pd.DataFrame:
    rev = by_store_year[by_store_year["fiscal_year"] == cfg["headline_year"]][
        ["store_id", "revenue_cad"]
    ]
    w = stg.merge(rev, on="store_id")
    return pd.DataFrame(
        [
            {
                "method": "simple",
                "latitude": w["latitude"].mean(),
                "longitude": w["longitude"].mean(),
            },
            {
                "method": "revenue_weighted",
                "latitude": (w["latitude"] * w["revenue_cad"]).sum()
                / w["revenue_cad"].sum(),
                "longitude": (w["longitude"] * w["revenue_cad"]).sum()
                / w["revenue_cad"].sum(),
            },
        ]
    )
