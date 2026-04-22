"""
Ranking engine: takes a user request (location + optional preferences) and
returns a ranked list of vegan restaurants from restaurants_final.
"""

import math
from dataclasses import dataclass, field

from config import GCP_PROJECT_ID, BQ_DATASET


@dataclass
class UserPreferences:
    lat: float
    lng: float
    max_distance_km: float = 2.0
    diet_tags: list[str] = field(default_factory=list)
    cuisine: str | None = None
    max_price_level: int = 4


@dataclass
class RankedRestaurant:
    osm_id: str
    name: str
    lat: float
    lng: float
    cuisine: str | None
    vegan_type: str
    vegan_score: float
    google_rating: float
    price_level: int
    signature_dishes: list[str]
    diet_tags: list[str]
    ai_summary: str
    distance_km: float
    final_score: float


# Used when BigQuery is not available (no credentials / empty DB)
def _mock_restaurants() -> list[RankedRestaurant]:
    return [
        RankedRestaurant(
            osm_id="node/1", name="Vegan Junk Food Bar", lat=52.3702, lng=4.8952,
            cuisine="american", vegan_type="fully_vegan", vegan_score=0.98,
            google_rating=4.6, price_level=2,
            signature_dishes=["loaded fries", "vegan burger", "mac n cheese"],
            diet_tags=["high-protein"],
            ai_summary="Amsterdam's most popular fully vegan junk food spot.",
            distance_km=0.4, final_score=0.91,
        ),
        RankedRestaurant(
            osm_id="node/2", name="TonTon Club West", lat=52.3731, lng=4.8821,
            cuisine="asian", vegan_type="vegan_friendly", vegan_score=0.82,
            google_rating=4.4, price_level=2,
            signature_dishes=["tofu ramen", "edamame", "miso soup"],
            diet_tags=["gluten-free", "high-protein"],
            ai_summary="Great vegan ramen and Asian bowls.",
            distance_km=0.9, final_score=0.85,
        ),
        RankedRestaurant(
            osm_id="node/3", name="Venkel", lat=52.3664, lng=4.9018,
            cuisine="mediterranean", vegan_type="vegan_friendly", vegan_score=0.76,
            google_rating=4.5, price_level=3,
            signature_dishes=["falafel wrap", "hummus bowl", "roasted veg"],
            diet_tags=["oil-free", "gluten-free"],
            ai_summary="Cosy Mediterranean spot with a strong dedicated vegan menu.",
            distance_km=1.2, final_score=0.81,
        ),
    ]


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng / 2) ** 2)
    return R * 2 * math.asin(math.sqrt(a))


def _distance_penalty(dist_km: float, max_km: float) -> float:
    return min(dist_km / max_km, 1.0)


def _diet_tag_bonus(restaurant_tags: list[str], wanted: list[str]) -> float:
    if not wanted:
        return 0.0
    matched = len(set(restaurant_tags) & set(wanted))
    return min(matched * 0.05, 0.10)


def rank(prefs: UserPreferences, limit: int = 10) -> list[RankedRestaurant]:
    try:
        from google.cloud import bigquery
        client = bigquery.Client(project=GCP_PROJECT_ID)
    except Exception as e:
        print(f"[rank] BQ client failed: {e}", flush=True)
        return _mock_restaurants()[:limit]

    lat_delta = prefs.max_distance_km / 111.0
    lng_delta = prefs.max_distance_km / (111.0 * math.cos(math.radians(prefs.lat)))

    cuisine_filter = ""
    if prefs.cuisine:
        safe_cuisine = prefs.cuisine.replace("'", "''")
        cuisine_filter = f"AND LOWER(cuisine) LIKE '%{safe_cuisine.lower()}%'"

    query = f"""
        SELECT
          e.osm_id, e.place_id, e.name, e.lat, e.lng, e.cuisine,
          e.google_rating, e.google_review_count, e.price_level,
          v.vegan_score, v.vegan_type, v.signature_dishes, v.diet_tags, v.ai_summary,
          ROUND(
            (v.vegan_score * 0.40) +
            (e.google_rating / 5 * 0.30) +
            (LEAST(e.google_review_count, 500) / 500 * 0.20) +
            (CASE e.price_level WHEN 0 THEN 0.10 WHEN 1 THEN 0.10 WHEN 2 THEN 0.07
             WHEN 3 THEN 0.04 ELSE 0.02 END)
          , 4) AS base_score
        FROM `{GCP_PROJECT_ID}.{BQ_DATASET}.restaurants_enriched` e
        INNER JOIN `{GCP_PROJECT_ID}.{BQ_DATASET}.vegan_scores` v USING (osm_id)
        WHERE (e.price_level IS NULL OR e.price_level <= {prefs.max_price_level})
          {cuisine_filter}
        ORDER BY base_score DESC
        LIMIT 500
    """
    try:
        rows = list(client.query(query).result())
    except Exception as e:
        print(f"[rank] BQ query failed: {e}", flush=True)
        return _mock_restaurants()[:limit]

    if not rows:
        print(f"[rank] BQ returned 0 rows, using mock", flush=True)
        return _mock_restaurants()[:limit]
    print(f"[rank] BQ returned {len(rows)} rows", flush=True)

    import json as _json
    results: list[RankedRestaurant] = []
    for row in rows:
        try:
            dishes = _json.loads(row.signature_dishes) if row.signature_dishes else []
            tags = _json.loads(row.diet_tags) if row.diet_tags else []
        except Exception:
            dishes, tags = [], []

        dist = _haversine_km(prefs.lat, prefs.lng, row.lat, row.lng)

        score = (
            row.vegan_score                        * 0.35
            + (row.google_rating / 5.0)            * 0.25
            + (1.0 - _distance_penalty(dist, prefs.max_distance_km)) * 0.25
            + _diet_tag_bonus(tags, prefs.diet_tags)
            + row.base_score                       * 0.05
        )

        results.append(RankedRestaurant(
            osm_id=row.osm_id, name=row.name, lat=row.lat, lng=row.lng,
            cuisine=row.cuisine, vegan_type=row.vegan_type,
            vegan_score=row.vegan_score, google_rating=row.google_rating,
            price_level=row.price_level or 0, signature_dishes=dishes,
            diet_tags=tags, ai_summary=row.ai_summary or "",
            distance_km=round(dist, 2), final_score=round(score, 4),
        ))

    results.sort(key=lambda r: r.final_score, reverse=True)
    return results[:limit]
