"""Stage 5, load: write tables to the staging and mart layers, plus a run manifest.

Locally these are CSV and Parquet files. Later the same function can write to
ADLS Gen2 (bronze/silver/gold) without changing the stages above it.
"""

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd


def write_table(df: pd.DataFrame, folder: Path, name: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.csv"
    df.to_csv(path, index=False)
    try:
        df.to_parquet(folder / f"{name}.parquet", index=False)
    except ImportError:
        pass  # pyarrow not installed; CSV is enough for now
    return path


def write_manifest(
    runs_dir: Path,
    run_id: str,
    config_path: Path,
    tables: dict[str, pd.DataFrame],
    checks: list[str],
    headline: float,
) -> Path:
    run_dir = runs_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy(config_path, run_dir / "revenue_assumptions.yaml")
    manifest = {
        "run_id": run_id,
        "finished_at_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "headline_revenue_cad": round(headline, 2),
        "checks": checks,
        "tables": {
            name: {"rows": len(df), "columns": list(df.columns)}
            for name, df in tables.items()
        },
    }
    path = run_dir / "manifest.json"
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return path
