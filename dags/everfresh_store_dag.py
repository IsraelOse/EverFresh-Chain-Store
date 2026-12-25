"""Airflow DAG skeleton for when the Airflow environment is set up (not needed to run locally).

The task runs the pipeline and returns the headline figure. The pipeline writes
tables only; reports are produced separately from Data/marts.
"""

from datetime import datetime

from airflow.decorators import dag, task


@dag(
    schedule=None,
    start_date=datetime(2026, 12, 1),
    catchup=False,
    tags=["everfresh-store", "revenue"],
)
def everfresh_store_revenue_buildup():

    @task
    def run_pipeline() -> float:
        from everfresh_store.pipeline import run

        return run()["headline"]

    run_pipeline()


everfresh_store_revenue_buildup()
