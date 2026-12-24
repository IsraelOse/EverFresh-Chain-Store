"""Airflow DAG skeleton for when the Airflow environment is set up (not needed to run locally).

The task runs the pipeline and returns the headline figure. The pipeline writes
tables only; reports are produced separately from Data/marts.
"""
from datetime import datetime

from airflow.decoratorsgit --version import dag, task


@dag(schedule=None, start_date=datetime(2026, 12, 1), catchup=False, tags=["everfresh", "revenue"])
def everfresh_revenue_buildup():

    @task
    def run_pipeline() -> float:
        from everfresh_revenue.pipeline import run
        return run()["headline"]

    run_pipeline()


everfresh_revenue_buildup()
