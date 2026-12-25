"""Stage 2, validate: data-quality checks on the seed and the config.

A failed check stops the run, the same way a failed test stops a dbt build.
"""

import re

import pandas as pd


class DataQualityError(Exception):
    pass


def validate(dim: pd.DataFrame, cfg: dict) -> list[str]:
    errors: list[str] = []
    formats = cfg["formats"]
    v = cfg["validation"]

    if not dim["store_id"].is_unique:
        errors.append(
            f"store_id not unique: {dim.loc[dim['store_id'].duplicated(), 'store_id'].tolist()}"
        )
    bad_ids = [s for s in dim["store_id"] if not re.fullmatch(r"EF-\d{3}", str(s))]
    if bad_ids:
        errors.append(f"store_id must match EF-###: {bad_ids}")
    if dim.isna().any().any():
        errors.append(f"nulls found in: {dim.columns[dim.isna().any()].tolist()}")

    unknown = sorted(set(dim["format"]) - set(formats))
    if unknown:
        errors.append(f"formats not in config: {unknown}")
    mix = dim["format"].value_counts().to_dict()
    if mix != cfg["expected_format_mix"]:
        errors.append(
            f"format mix {mix} does not match approved mix {cfg['expected_format_mix']}"
        )

    if (
        not dim["latitude"].between(*v["lat_range"]).all()
        or not dim["longitude"].between(*v["lon_range"]).all()
    ):
        out = dim.loc[
            ~(
                dim["latitude"].between(*v["lat_range"])
                & dim["longitude"].between(*v["lon_range"])
            ),
            "store_id",
        ]
        errors.append(
            f"coordinates outside the Niagara to London corridor: {out.tolist()}"
        )

    first = pd.Timestamp(v["first_open_date"])
    last = pd.Timestamp(f"{cfg['headline_year']}-12-31")
    bad_dates = dim.loc[~dim["opened_date"].between(first, last), "store_id"].tolist()
    if bad_dates:
        errors.append(
            f"opened_date outside {first.date()} to {last.date()}: {bad_dates}"
        )

    for name, f in formats.items():
        lo, hi = f["basket_range_cad"]
        if not lo <= f["basket_cad"] <= hi:
            errors.append(
                f"{name} basket {f['basket_cad']} outside its own range {lo}-{hi}"
            )
        if f["baskets_per_day"] <= 0:
            errors.append(f"{name} has a non-positive driver")

    bad_sqft = dim.loc[dim["sq_ft"] <= 0, "store_id"].tolist()
    if bad_sqft:
        errors.append(f"sq_ft must be positive: {bad_sqft}")

    if cfg["headline_year"] not in cfg["history_years"]:
        errors.append("headline_year must be one of history_years")

    if errors:
        raise DataQualityError(
            "Data-quality checks failed:\n  - " + "\n  - ".join(errors)
        )
    return [f"{len(dim)} stores passed all checks; mix {mix}"]
