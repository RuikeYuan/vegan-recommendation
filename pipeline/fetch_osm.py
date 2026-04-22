"""
Step 1 of pipeline: fetch all restaurants in Amsterdam from OpenStreetMap
via the Overpass API, then write results to BigQuery restaurants_raw.
"""

import json
import uuid
from datetime import datetime, timezone

import requests
from google.cloud import bigquery

from config import GCP_PROJECT_ID, BQ_DATASET, AMSTERDAM_BBOX

OVERPASS_URL = "https://overpass-api.de/api/interpreter"

# Returns every node/way tagged amenity=restaurant (or cafe/fast_food) inside bbox.
# We cast ways to a center-point so every result has a single lat/lng.
OVERPASS_QUERY = """
[out:json][timeout:60];
(
  node["amenity"~"^(restaurant|cafe|fast_food)$"]({bbox});
  way ["amenity"~"^(restaurant|cafe|fast_food)$"]({bbox});
);
out center tags;
""".format(
    bbox="{},{},{},{}".format(*AMSTERDAM_BBOX)
)


def fetch_osm_restaurants() -> list[dict]:
    headers = {
        "User-Agent": "vegan-recommend/1.0 (research project)",
        "Accept": "application/json",
        "Content-Type": "application/x-www-form-urlencoded",
    }
    resp = requests.post(OVERPASS_URL, data={"data": OVERPASS_QUERY}, headers=headers, timeout=90)
    resp.raise_for_status()
    elements = resp.json().get("elements", [])
    print(f"[OSM] fetched {len(elements)} raw elements")
    return elements


def parse_element(el: dict) -> dict | None:
    tags = el.get("tags", {})
    name = tags.get("name")
    if not name:
        return None

    if el["type"] == "node":
        lat, lng = el.get("lat"), el.get("lon")
    else:
        center = el.get("center", {})
        lat, lng = center.get("lat"), center.get("lon")

    if lat is None or lng is None:
        return None

    return {
        "osm_id": f"{el['type']}/{el['id']}",
        "name": name,
        "lat": lat,
        "lng": lng,
        "cuisine": tags.get("cuisine"),
        "diet_vegan": tags.get("diet:vegan"),
        "diet_vegetarian": tags.get("diet:vegetarian"),
        "opening_hours": tags.get("opening_hours"),
        "website": tags.get("website"),
        "phone": tags.get("phone"),
        "raw_tags": json.dumps(tags),
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }


def load_to_bigquery(rows: list[dict]) -> None:
    client = bigquery.Client(project=GCP_PROJECT_ID)
    table_ref = f"{GCP_PROJECT_ID}.{BQ_DATASET}.restaurants_raw"

    errors = client.insert_rows_json(table_ref, rows)
    if errors:
        raise RuntimeError(f"BigQuery insert errors: {errors}")
    print(f"[BQ] inserted {len(rows)} rows into {table_ref}")


def run() -> None:
    elements = fetch_osm_restaurants()
    rows = [r for el in elements if (r := parse_element(el)) is not None]
    print(f"[OSM] parsed {len(rows)} named restaurants")
    load_to_bigquery(rows)


if __name__ == "__main__":
    run()
