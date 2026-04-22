"""
Step 3 of pipeline: for every restaurant in restaurants_enriched that has
reviews, call Claude to produce a vegan_score + structured tags, then write
to vegan_scores.
"""

import json
import time
from datetime import datetime, timezone

import litellm
from google.cloud import bigquery

from config import GCP_PROJECT_ID, BQ_DATASET, GROQ_API_KEY

litellm.api_key = GROQ_API_KEY
client_bq = bigquery.Client(project=GCP_PROJECT_ID)

SYSTEM_PROMPT = """You are a vegan food expert who analyses restaurant reviews.
You always respond with valid JSON only — no markdown, no commentary."""

USER_PROMPT_TEMPLATE = """Analyse these reviews for the restaurant "{name}" (cuisine: {cuisine}).

Reviews:
{reviews}

Return a JSON object with exactly these fields:
{{
  "vegan_score": <float 0.0–1.0>,
  "vegan_type": <"fully_vegan" | "vegan_friendly" | "has_vegan_options" | "not_vegan">,
  "signature_dishes": [<up to 5 dish name strings>],
  "diet_tags": [<subset of: "gluten-free", "high-protein", "raw", "oil-free", "nut-free", "soy-free">],
  "ai_summary": <one sentence: why this restaurant is or isn't good for vegans>
}}

Scoring guide:
  1.0 = menu is 100% vegan
  0.8 = dedicated vegan section, many great choices
  0.6 = a few solid vegan options but mostly omni
  0.3 = technically possible to eat vegan but difficult
  0.0 = no vegan options mentioned at all"""


def score_restaurant(name: str, cuisine: str | None, reviews: list[str]) -> dict | None:
    if not reviews:
        return None

    review_block = "\n".join(f"- {r[:200]}" for r in reviews[:8])  # cap tokens
    prompt = USER_PROMPT_TEMPLATE.format(
        name=name,
        cuisine=cuisine or "unknown",
        reviews=review_block,
    )

    for attempt in range(3):
        try:
            message = litellm.completion(
                model="groq/llama-3.1-8b-instant",
                max_tokens=400,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
            )
            break
        except litellm.RateLimitError as e:
            err_str = str(e)
            # Daily token limit can't be recovered with a short sleep
            if "tokens per day" in err_str or "TPD" in err_str:
                print(f"  [daily limit reached] {err_str[:120]}", flush=True)
                return None
            wait = 15 * (attempt + 1)
            print(f"  [rate limit] waiting {wait}s...", flush=True)
            time.sleep(wait)
            if attempt == 2:
                return None

    raw = message.choices[0].message.content.strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        print(f"  [warn] bad JSON for {name}: {raw[:80]}")
        return None


def run() -> None:
    # Fetch restaurants that have reviews but no vegan score yet.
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
        LIMIT 200
    """
    rows = list(client_bq.query(query).result())
    print(f"[Tagger] {len(rows)} restaurants to score", flush=True)

    score_rows = []
    for row in rows:
        result = score_restaurant(row.name, row.cuisine, list(row.reviews))
        if not result:
            continue
        now = datetime.now(timezone.utc).isoformat()
        score_rows.append({
            "osm_id": row.osm_id,
            "place_id": row.place_id,
            "name": row.name,
            "vegan_score": result.get("vegan_score", 0.0),
            "vegan_type": result.get("vegan_type", "not_vegan"),
            "signature_dishes": json.dumps(result.get("signature_dishes", [])),
            "diet_tags": json.dumps(result.get("diet_tags", [])),
            "ai_summary": result.get("ai_summary", ""),
            "review_count_used": len(row.reviews),
            "scored_at": now,
        })
        print(f"  scored: {row.name} -> {result.get('vegan_type')} ({result.get('vegan_score')})", flush=True)

    if score_rows:
        errs = client_bq.insert_rows_json(f"{GCP_PROJECT_ID}.{BQ_DATASET}.vegan_scores", score_rows)
        if errs:
            raise RuntimeError(f"vegan_scores insert errors: {errs}")
        print(f"[BQ] inserted {len(score_rows)} vegan score rows", flush=True)


if __name__ == "__main__":
    run()
