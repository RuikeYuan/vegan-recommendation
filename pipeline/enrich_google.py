"""
Step 2 of pipeline: for every row in restaurants_raw, look up the restaurant
on Google Places, attach rating / review_count / price_level, and write to
restaurants_enriched.  Also dumps raw reviews to reviews_raw.
"""

import hashlib
import time
from datetime import datetime, timezone

import requests
from google.cloud import bigquery

from config import GCP_PROJECT_ID, BQ_DATASET, GOOGLE_PLACES_API_KEY

PLACES_SEARCH_URL = "https://maps.googleapis.com/maps/api/place/findplacefromtext/json"
PLACES_DETAILS_URL = "https://maps.googleapis.com/maps/api/place/details/json"

# Fields we need — keep this list tight to minimize API cost.
DETAIL_FIELDS = "place_id,name,rating,user_ratings_total,price_level,opening_hours,website,formatted_phone_number,reviews"


def find_place_id(name: str, lat: float, lng: float) -> str | None:
    params = {
        "input": name,
        "inputtype": "textquery",
        "locationbias": f"point:{lat},{lng}",
        "fields": "place_id",
        "key": GOOGLE_PLACES_API_KEY,
    }
    resp = requests.get(PLACES_SEARCH_URL, params=params, timeout=10)
    resp.raise_for_status()
    candidates = resp.json().get("candidates", [])
    return candidates[0]["place_id"] if candidates else None


def get_place_details(place_id: str) -> dict:
    params = {
        "place_id": place_id,
        "fields": DETAIL_FIELDS,
        "key": GOOGLE_PLACES_API_KEY,
    }
    resp = requests.get(PLACES_DETAILS_URL, params=params, timeout=10)
    resp.raise_for_status()
    return resp.json().get("result", {})


def build_enriched_row(raw: dict, place_id: str, details: dict) -> dict:
    now = datetime.now(timezone.utc).isoformat()
    hours = details.get("opening_hours", {}).get("weekday_text")
    return {
        "osm_id": raw["osm_id"],
        "place_id": place_id,
        "name": raw["name"],
        "lat": raw["lat"],
        "lng": raw["lng"],
        "cuisine": raw.get("cuisine"),
        "diet_vegan": raw.get("diet_vegan"),
        "diet_vegetarian": raw.get("diet_vegetarian"),
        "google_rating": details.get("rating"),
        "google_review_count": details.get("user_ratings_total"),
        "price_level": details.get("price_level"),
        "opening_hours": ", ".join(hours) if hours else None,
        "website": details.get("website") or raw.get("website"),
        "phone": details.get("formatted_phone_number") or raw.get("phone"),
        "enriched_at": now,
    }


def build_review_rows(osm_id: str, place_id: str, details: dict) -> list[dict]:
    now = datetime.now(timezone.utc).isoformat()
    rows = []
    for r in details.get("reviews", []):
        text = r.get("text", "")
        review_id = hashlib.md5(f"{place_id}{r.get('time')}{text[:40]}".encode()).hexdigest()
        rows.append({
            "review_id": review_id,
            "place_id": place_id,
            "osm_id": osm_id,
            "author_name": r.get("author_name"),
            "rating": r.get("rating"),
            "text": text,
            "time_epoch": r.get("time"),
            "language": r.get("language"),
            "fetched_at": now,
        })
    return rows


def run() -> None:
    client = bigquery.Client(project=GCP_PROJECT_ID)

    # Load all rows from restaurants_raw that are not yet enriched.
    query = f"""
        SELECT r.*
        FROM `{GCP_PROJECT_ID}.{BQ_DATASET}.restaurants_raw` r
        LEFT JOIN `{GCP_PROJECT_ID}.{BQ_DATASET}.restaurants_enriched` e USING (osm_id)
        WHERE e.osm_id IS NULL
        LIMIT 500
    """
    raw_rows = list(client.query(query).result())
    print(f"[Enrich] {len(raw_rows)} restaurants to enrich")

    enriched, reviews = [], []
    for row in raw_rows:
        raw = dict(row)
        try:
            place_id = find_place_id(raw["name"], raw["lat"], raw["lng"])
            if not place_id:
                continue
            details = get_place_details(place_id)
            enriched.append(build_enriched_row(raw, place_id, details))
            reviews.extend(build_review_rows(raw["osm_id"], place_id, details))
            time.sleep(0.05)   # stay well under 50 QPS
        except Exception as exc:
            print(f"  [warn] {raw['name']}: {exc}")

    if enriched:
        errs = client.insert_rows_json(f"{GCP_PROJECT_ID}.{BQ_DATASET}.restaurants_enriched", enriched)
        if errs:
            raise RuntimeError(f"enriched insert errors: {errs}")
        print(f"[BQ] inserted {len(enriched)} enriched rows")

    if reviews:
        errs = client.insert_rows_json(f"{GCP_PROJECT_ID}.{BQ_DATASET}.reviews_raw", reviews)
        if errs:
            raise RuntimeError(f"reviews insert errors: {errs}")
        print(f"[BQ] inserted {len(reviews)} review rows")


if __name__ == "__main__":
    run()
