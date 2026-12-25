# EverFresh Store

Data pipelines for EverFresh Store, the fictional 11-store grocery chain in the Grocery Analytics Program. The first pipeline is the revenue build-up: it turns the store master and the revenue assumptions into staging and mart tables. The pipeline produces data only. Sponsor reports are built separately from `Data/marts` by the head analyst and handed over, so no report code lives in this repo.

## Layout

```
config/revenue_assumptions.yaml   all assumptions (baskets, traffic, sq ft, sensitivity grid, CPI)
Data/seeds/dim_store.xlsx         store master workbook (sheet dim_store), the single source of truth for store_id
Data/staging/                     stg_store, fct_store_daily_revenue   (generated)
Data/marts/                       mart_* tables                        (generated)
Data/_runs/<run_id>/              manifest.json + copy of the config used (generated)
src/everfresh_store/            the pipeline package
tests/                            pytest checks
dags/                             Airflow DAG skeleton for later
```

## Folder structure and why

The layout follows two common conventions: Cookiecutter Data Science (separate raw inputs, generated data, source code and docs) and the dbt project layout (seeds, staging models, marts).

| Folder | Purpose | Why it is separate |
|---|---|---|
| `config/` | Model assumptions in YAML | Numbers change without touching code; every run records which config it used |
| `Data/seeds/` | Hand-maintained reference data (store master, category schema) | Small, versioned inputs the pipeline depends on, like dbt seeds. The only part of `Data/` in git |
| `Data/staging/`, `Data/marts/`, `Data/_runs/` | Generated tables and run manifests | Reproducible from code and seeds, so kept out of git |
| `src/everfresh_store/` | The pipeline package | `src/` layout stops tests from accidentally importing local files instead of the installed package |
| `tests/` | pytest checks | Run in pre-commit and later in CI |
| `dags/` | Airflow DAG definitions | Orchestration is kept apart from pipeline logic so the pipeline runs without Airflow |
| `.github/` | PR and issue templates | Standardises how work is proposed and reviewed |

## Stages

| # | Stage | Module | Output |
|---|-------|--------|--------|
| 1 | Extract | `extract.py` | typed store master read from the Excel workbook |
| 2 | Validate | `validate.py` | stops the run on unique-ID, format-mix, date, coordinate or config errors |
| 3 | Transform | `transform.py` | `stg_store`, `fct_store_daily_revenue` (store x day), yearly and format marts, DC centroid |
| 4 | Analyse | `analysis.py` | two-way and one-way sensitivity, reviewer-target check, $38.08 reconciliation |
| 5 | Load | `load.py` | CSV + Parquet per table, run manifest |

## Run

```bash
uv sync                           # install the pipeline plus dev tools (pytest, ruff, pre-commit)
uv run everfresh-store          # run the pipeline
uv run pytest -q                  # tests
uv run pre-commit install         # once per clone: lint and format on every commit

uv sync --extra airflow           # only when working on the DAG (Airflow runs on Linux: WSL2 or Docker)
```

To test a scenario, copy the YAML, change it, and run `everfresh-store --config path/to/copy.yaml` (with `uv run`). The run manifest records which config produced which numbers.

## Conventions

- Assumptions live in YAML, never in code. Store facts (format, opening date, square footage) live in the Excel store master.
- To add or change a store, edit `Data/seeds/dim_store.xlsx` in Excel, save, and re-run. The workbook path and sheet name are set under `store_master` in the YAML. Keep the sheet name `dim_store` and the header row as is.
- `store_id` (EF-001 to EF-011) is the only store identifier and the join key everywhere. Extra or legacy identifier columns in the source are not propagated.
- The fact table's grain is one store per day, so later feeds (weather, fuel, promotions, POS) join on `store_id` + `date`.
- `Data/staging`, `Data/marts`, `Data/_runs` are generated, so keep them out of git.
- The mart tables are the hand-off contract for reporting. Renaming or dropping a mart column is a breaking change: note it in the PR description.
