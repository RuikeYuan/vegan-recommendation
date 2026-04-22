import sys
sys.path.insert(0, '.')
from config import GCP_PROJECT_ID, BQ_DATASET
from google.cloud import bigquery

client = bigquery.Client(project=GCP_PROJECT_ID)

for table in ["restaurants_raw", "restaurants_enriched", "reviews_raw", "vegan_scores"]:
    q = f"SELECT COUNT(*) as cnt FROM `{GCP_PROJECT_ID}.{BQ_DATASET}.{table}`"
    cnt = list(client.query(q).result())[0].cnt
    print(f"{table}: {cnt} rows")
