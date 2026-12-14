"""Optional Airflow 3 deployment: install this DAG in an environment containing the project."""
from datetime import datetime, timedelta

from airflow.sdk import dag, task


@dag(schedule="0 3 * * *", start_date=datetime(2026, 1, 1), catchup=False,
     max_active_runs=1, default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
     tags=["peopleops"])
def peopleops_nightly():
    @task
    def run(kind: str):
        from pipelines.worker import execute
        execute(kind)
    run("ingestion") >> run("evaluation") >> run("report")


peopleops_nightly()
