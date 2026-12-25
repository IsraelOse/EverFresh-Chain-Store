"""Stage 4, analyse: sensitivity, reviewer-target check and benchmark reconciliation."""

import pandas as pd

from .transform import fct_store_daily_revenue


def _headline_revenue(stg, cfg, basket_mult=1.0, traffic_mult=1.0) -> float:
    fct = fct_store_daily_revenue(
        stg, cfg, basket_mult, traffic_mult, years=[cfg["headline_year"]]
    )
    return float(fct["revenue_cad"].sum())


def mart_sensitivity_two_way(stg: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    s = cfg["sensitivity"]
    rows = []
    for b in s["basket_multipliers"]:
        for t in s["traffic_multipliers"]:
            rows.append(
                {
                    "basket_change": round(b - 1, 4),
                    "baskets_per_day_change": round(t - 1, 4),
                    "revenue_cad": _headline_revenue(stg, cfg, b, t),
                }
            )
    return pd.DataFrame(rows)


def mart_sensitivity_one_way(stg: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    base = _headline_revenue(stg, cfg)
    rows = []
    for fmt in cfg["formats"]:
        for driver, col in [
            ("basket", "basket_cad"),
            ("baskets_per_day", "baskets_per_day"),
        ]:
            lo, hi = cfg["sensitivity"]["one_way"][driver]
            deltas = {}
            for label, m in (("low", lo), ("high", hi)):
                s2 = stg.copy()
                s2.loc[s2["format"] == fmt, col] = s2.loc[s2["format"] == fmt, col] * m
                deltas[label] = _headline_revenue(s2, cfg) - base
            rows.append(
                {
                    "format": fmt,
                    "driver": driver,
                    "low_change": round(lo - 1, 4),
                    "high_change": round(hi - 1, 4),
                    "delta_low_cad": deltas["low"],
                    "delta_high_cad": deltas["high"],
                }
            )
    return pd.DataFrame(rows).sort_values(
        "delta_high_cad", ascending=False, ignore_index=True
    )


def mart_reviewer_targets(buildup: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """What Full-store traffic each reviewer target would require."""
    full = buildup.set_index("format").loc["Full"]
    non_full = buildup.loc[buildup["format"] != "Full", "format_revenue"].sum()
    rows = []
    for target in cfg["sensitivity"]["reviewer_targets_cad"]:
        per_store = (target - non_full) / full["stores"]
        bpd = per_store / (full["basket_cad"] * full["days"])
        rows.append(
            {
                "target_revenue_cad": target,
                "full_baskets_per_day_needed": bpd,
                "full_sales_per_sq_ft": per_store / full["sq_ft"],
            }
        )
    return pd.DataFrame(rows)


def mart_benchmark_reconciliation(cfg: dict) -> pd.DataFrame:
    r = cfg["benchmark_reconciliation"]
    trips = r["occasions_per_13_weeks"] * 52 / 13
    factor = 1.0
    for y, chg in sorted(r["food_cpi_changes"].items()):
        if int(y) <= r["reference_year"]:
            factor *= 1 + chg
    food_2026 = r["ontario_food_from_stores_2023"] * factor
    per_trip_2026 = food_2026 / trips
    return pd.DataFrame(
        [
            {"step": "occasions_per_year", "value": trips},
            {
                "step": "naive_spend_per_trip",
                "value": r["ontario_food_from_stores_2023"] / trips,
            },
            {"step": "cpi_factor_2023_to_ref", "value": factor},
            {"step": "ontario_food_spend_per_trip_ref_year", "value": per_trip_2026},
            {
                "step": "implied_non_food_share",
                "value": 1 - per_trip_2026 / r["market_basket_cad"],
            },
            {"step": "market_basket_x_trips", "value": r["market_basket_cad"] * trips},
        ]
    )
