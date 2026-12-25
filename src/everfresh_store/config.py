"""Load the assumptions file and the project paths."""

from dataclasses import dataclass
from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Paths:
    root: Path = PROJECT_ROOT

    @property
    def config(self) -> Path:
        return self.root / "config" / "revenue_assumptions.yaml"

    @property
    def staging(self) -> Path:
        return self.root / "Data" / "staging"

    @property
    def marts(self) -> Path:
        return self.root / "Data" / "marts"

    @property
    def runs(self) -> Path:
        return self.root / "Data" / "_runs"

    def resolve(self, relative: str) -> Path:
        p = Path(relative)
        return p if p.is_absolute() else self.root / p


def load_config(path: Path | None = None) -> dict:
    path = path or Paths().config
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    required = {
        "store_master",
        "headline_year",
        "history_years",
        "formats",
        "expected_format_mix",
        "sensitivity",
        "benchmark_reconciliation",
        "validation",
    }
    missing = required - cfg.keys()
    if missing:
        raise KeyError(f"Config is missing keys: {sorted(missing)}")
    return cfg
