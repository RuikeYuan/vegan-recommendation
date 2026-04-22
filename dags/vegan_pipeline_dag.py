"""
Airflow DAG: vegan_recommend_pipeline

Schedule: every Sunday 02:00 UTC
Tasks (sequential):
  1. fetch_osm        → pull Amsterdam restaurants from OpenStreetMap
  2. enrich_google    → add Google Places rating + reviews
  3. ai_vegan_tagging → score vegan quality with Claude
"""

import sys
import os
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

# Add project root to sys.path so pipeline modules are importable.
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


default_args = {
    "owner": "vegan-recommend",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "email_on_failure": False,
}

with DAG(
    dag_id="vegan_recommend_pipeline",
    description="Weekly pipeline: OSM → Google enrich → AI vegan tagging",
    start_date=datetime(2025, 1, 1),
    schedule="0 2 * * 0",   # every Sunday at 02:00 UTC
    catchup=False,
    default_args=default_args,
    tags=["vegan", "pipeline"],
) as dag:

    def run_fetch_osm():
        from pipeline.fetch_osm import run
        run()

    def run_enrich_google():
        from pipeline.enrich_google import run
        run()

    def run_ai_tagging():
        from ai.vegan_tagger import run
        run()

    fetch_osm = PythonOperator(
        task_id="fetch_osm",
        python_callable=run_fetch_osm,
    )

    enrich_google = PythonOperator(
        task_id="enrich_google",
        python_callable=run_enrich_google,
    )

    ai_tagging = PythonOperator(
        task_id="ai_vegan_tagging",
        python_callable=run_ai_tagging,
    )

    # Step 1 → Step 2 → Step 3
    fetch_osm >> enrich_google >> ai_tagging
