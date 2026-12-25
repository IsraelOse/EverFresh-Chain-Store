"""Run with: pytest -q"""

import pandas as pd
import pytest

from everfresh_revenue import analysis, extract, transform
from everfresh_revenue.config import Paths, load_config
from everfresh_revenue.validate import DataQualityError, validate


@pytest.fixture(scope="module")
def cfg():
    return load_config()


@pytest.fixture(scope="module")
def dim(cfg):
    sm = cfg["store_master"]
    return extract.extract_dim_store(Paths().resolve(sm["path"]), sm["sheet"])


@pytest.fixture(scope="module")
def stg(dim, cfg):
    return transform.stg_store(dim, cfg)


@pytest.fixture(scope="module")
def fct(stg, cfg):
    return transform.fct_store_daily_revenue(stg, cfg)


def test_seed_passes_validation(dim, cfg):
    validate(dim, cfg)


def test_extract_keeps_only_master_columns(tmp_path):
    source = pd.DataFrame(
        [
            {
                "store_id": "EF-001",
                "store_name": "EverFresh Test",
                "town": "Toronto",
                "format": "Full",
                "opened_date": pd.Timestamp("2021-01-01"),
                "latitude": 43.7,
                "longitude": -79.4,
                "store sq_ft": 35000,
                "old_id": "EF-017",
            }
        ]
    )
    path = tmp_path / "dim_store.xlsx"
    source.to_excel(path, sheet_name="dim_store", index=False)

    dim = extract.extract_dim_store(path, "dim_store")

    assert list(dim.columns) == extract.DIM_STORE_COLUMNS
    assert dim.loc[0, "sq_ft"] == 35000


def test_workbook_has_no_legacy_column():
    cfg = load_config()
    raw = pd.read_excel(
        Paths().resolve(cfg["store_master"]["path"]),
        sheet_name=cfg["store_master"]["sheet"],
    )
    assert not [
        c
        for c in raw.columns
        if "legacy" in str(c).lower() or "lagacy" in str(c).lower()
    ]


def test_duplicate_store_id_fails(dim, cfg):
    bad = pd.concat([dim, dim.iloc[[0]]], ignore_index=True)
    with pytest.raises(DataQualityError):
        validate(bad, cfg)


def test_wrong_format_mix_fails(dim, cfg):
    bad = dim.copy()
    bad.loc[bad["store_id"] == "EF-009", "format"] = "Express"
    with pytest.raises(DataQualityError, match="format mix"):
        validate(bad, cfg)


def test_headline_revenue_fy2026(stg, fct, cfg):
    buildup = transform.mart_format_buildup(stg, fct, cfg)
    assert buildup["format_revenue"].sum() == pytest.approx(166_330_500)


def test_no_revenue_before_opening(fct, stg):
    first_sale = fct.groupby("store_id")["date"].min()
    opened = stg.set_index("store_id")["opened_date"]
    assert (
        first_sale.loc[opened.index] >= opened.clip(lower=pd.Timestamp("2021-01-01"))
    ).all()


def test_store_days_2024_leap_year(fct):
    full_year = fct[(fct["fiscal_year"] == 2024) & (fct["store_id"] == "EF-001")]
    assert len(full_year) == 366


def test_sensitivity_base_cell_equals_headline(stg, cfg):
    two = analysis.mart_sensitivity_two_way(stg, cfg)
    base = two[(two["basket_change"] == 0) & (two["baskets_per_day_change"] == 0)][
        "revenue_cad"
    ].iloc[0]
    assert base == pytest.approx(166_330_500)


def test_reconciliation_numbers(cfg):
    rec = analysis.mart_benchmark_reconciliation(cfg).set_index("step")["value"]
    assert rec["occasions_per_year"] == pytest.approx(254.4)
    assert rec["naive_spend_per_trip"] == pytest.approx(31.34, abs=0.01)
    assert rec["ontario_food_spend_per_trip_ref_year"] == pytest.approx(34.48, abs=0.01)


def test_pipeline_writes_tables_and_no_reports(tmp_path):
    import importlib.util
    import shutil

    from everfresh_revenue.pipeline import run

    root = Paths().root
    shutil.copytree(root / "config", tmp_path / "config")
    shutil.copytree(root / "Data" / "seeds", tmp_path / "Data" / "seeds")

    result = run(paths=Paths(root=tmp_path))

    assert result["headline"] == pytest.approx(166_330_500)
    assert (tmp_path / "Data" / "marts" / "mart_format_buildup.csv").exists()
    produced = {p.suffix.lower() for p in tmp_path.rglob("*") if p.is_file()}
    assert not produced & {".pdf", ".docx", ".pptx", ".html"}
    assert not (tmp_path / "reports").exists()
    assert importlib.util.find_spec("everfresh_revenue.report") is None
