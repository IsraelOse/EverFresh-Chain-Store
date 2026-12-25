"""Orchestrates the stages: extract -> validate -> transform -> analyse -> load.

Run:  python -m everfresh_store.pipeline   (or: uv run everfresh-store)

The pipeline stops at data. Its contract is the tables in Data/marts plus the run
manifest in Data/_runs. Reports are produced outside the pipeline from those tables.
Each stage is a plain function, so an Airflow DAG can call them one task at a time (see dags/).
"""

import argparse
import logging
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from . import analysis, extract, load, transform
from .config import Paths, load_config
from .validate import DataQualityError, validate

log = logging.getLogger("everfresh_store")


def run(config_path: Path | None = None, paths: Paths | None = None) -> dict:
    paths = paths or Paths()
    config_path = config_path or paths.config
    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    t0 = time.perf_counter()
    log.info("run %s started", run_id)

    cfg = load_config(config_path)

    log.info("[1/5] extract")
    sm = cfg["store_master"]
    dim = extract.extract_dim_store(paths.resolve(sm["path"]), sm["sheet"])
    log.info("      %s rows from %s [%s]", len(dim), sm["path"], sm["sheet"])

    log.info("[2/5] validate")
    checks = validate(dim, cfg)
    for c in checks:
        log.info("      %s", c)

    log.info("[3/5] transform")
    stg = transform.stg_store(dim, cfg)
    fct = transform.fct_store_daily_revenue(stg, cfg)
    by_store_year = transform.mart_revenue_by_store_year(fct)
    by_year = transform.mart_revenue_by_year(fct)
    buildup = transform.mart_format_buildup(stg, fct, cfg)
    centroid = transform.mart_dc_centroid(stg, by_store_year, cfg)

    log.info("[4/5] analyse")
    two_way = analysis.mart_sensitivity_two_way(stg, cfg)
    one_way = analysis.mart_sensitivity_one_way(stg, cfg)
    targets = analysis.mart_reviewer_targets(buildup, cfg)
    recon = analysis.mart_benchmark_reconciliation(cfg)

    log.info("[5/5] load")
    staging = {"stg_store": stg, "fct_store_daily_revenue": fct}
    marts = {
        "mart_revenue_by_store_year": by_store_year,
        "mart_revenue_by_year": by_year,
        "mart_format_buildup": buildup,
        "mart_sensitivity_two_way": two_way,
        "mart_sensitivity_one_way": one_way,
        "mart_reviewer_targets": targets,
        "mart_benchmark_reconciliation": recon,
        "mart_dc_centroid": centroid,
    }
    for name, df in staging.items():
        load.write_table(df, paths.staging, name)
    for name, df in marts.items():
        load.write_table(df, paths.marts, name)
    headline = float(buildup["format_revenue"].sum())
    manifest = load.write_manifest(
        paths.runs, run_id, config_path, {**staging, **marts}, checks, headline
    )
    log.info(
        "      headline FY%s revenue: $%s", cfg["headline_year"], f"{headline:,.0f}"
    )
    log.info("      manifest: %s", manifest.relative_to(paths.root))

    log.info("run %s finished in %.1fs", run_id, time.perf_counter() - t0)
    return {"run_id": run_id, "headline": headline, **marts}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="EverFresh Store pipeline: revenue build-up"
    )
    p.add_argument(
        "--config",
        type=Path,
        default=None,
        help="path to an assumptions YAML (default: config/revenue_assumptions.yaml)",
    )
    args = p.parse_args(argv)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )
    try:
        run(args.config)
    except DataQualityError as e:
        log.error(str(e))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
