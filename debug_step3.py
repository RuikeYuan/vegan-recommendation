import sys, traceback
sys.path.insert(0, '.')
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

print("=== debug_step3 start ===", flush=True)

try:
    print("importing config...", flush=True)
    from config import GCP_PROJECT_ID, BQ_DATASET, GROQ_API_KEY
    print(f"  GCP_PROJECT_ID={GCP_PROJECT_ID!r}", flush=True)
    print(f"  BQ_DATASET={BQ_DATASET!r}", flush=True)
    print(f"  GROQ_API_KEY set={bool(GROQ_API_KEY)}", flush=True)

    print("importing litellm...", flush=True)
    import litellm
    litellm.api_key = GROQ_API_KEY
    print("  litellm ok", flush=True)

    print("importing bigquery...", flush=True)
    from google.cloud import bigquery
    client_bq = bigquery.Client(project=GCP_PROJECT_ID)
    print("  bigquery client ok", flush=True)

    print("running BQ query...", flush=True)
    query = f"""
        SELECT
          e.osm_id,
          e.place_id,
          e.name,
          e.cuisine,
          ARRAY_AGG(r.text IGNORE NULLS ORDER BY r.rating DESC LIMIT 20) AS reviews
        FROM `{GCP_PROJECT_ID}.{BQ_DATASET}.restaurants_enriched` e
        JOIN `{GCP_PROJECT_ID}.{BQ_DATASET}.reviews_raw` r ON r.place_id = e.place_id
        LEFT JOIN `{GCP_PROJECT_ID}.{BQ_DATASET}.vegan_scores` v ON v.osm_id = e.osm_id
        WHERE v.osm_id IS NULL
          AND r.text IS NOT NULL
        GROUP BY e.osm_id, e.place_id, e.name, e.cuisine
        LIMIT 3
    """
    rows = list(client_bq.query(query).result())
    print(f"  got {len(rows)} rows", flush=True)

    if rows:
        row = rows[0]
        print(f"  first restaurant: {row.name!r}", flush=True)
        print(f"  reviews count: {len(row.reviews)}", flush=True)

        print("calling litellm.completion...", flush=True)
        message = litellm.completion(
            model="groq/llama-3.3-70b-versatile",
            max_tokens=512,
            messages=[
                {"role": "system", "content": "You are a vegan food expert. Respond with valid JSON only."},
                {"role": "user", "content": f'Rate this restaurant for vegans: {row.name}. Reviews: {str(row.reviews[:2])[:300]}. Return: {{"vegan_score": 0.5, "vegan_type": "has_vegan_options", "signature_dishes": [], "diet_tags": [], "ai_summary": "test"}}'},
            ],
        )
        print(f"  litellm response: {message.choices[0].message.content[:100]!r}", flush=True)

    print("=== debug_step3 SUCCESS ===", flush=True)

except Exception as e:
    print(f"\nCRASH: {type(e).__name__}: {e}", flush=True)
    traceback.print_exc()
    sys.exit(1)
