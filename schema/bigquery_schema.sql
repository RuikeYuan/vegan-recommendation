-- ============================================================
-- Table 1: restaurants_raw
-- Source: OpenStreetMap via Overpass API
-- ============================================================
CREATE TABLE IF NOT EXISTS `veganre.vegan_recommend.restaurants_raw` (
  osm_id          STRING    NOT NULL,
  name            STRING,
  lat             FLOAT64,
  lng             FLOAT64,
  cuisine         STRING,
  diet_vegan      STRING,   -- "yes" / "only" / "no" / NULL (from OSM tags)
  diet_vegetarian STRING,
  opening_hours   STRING,
  website         STRING,
  phone           STRING,
  raw_tags        JSON,
  fetched_at      TIMESTAMP NOT NULL
)
PARTITION BY DATE(fetched_at)
OPTIONS (description = "Raw restaurant data from OpenStreetMap");


-- ============================================================
-- Table 2: restaurants_enriched
-- Source: restaurants_raw + Google Places API
-- ============================================================
CREATE TABLE IF NOT EXISTS `veganre.vegan_recommend.restaurants_enriched` (
  osm_id              STRING    NOT NULL,
  place_id            STRING,   -- Google Places ID
  name                STRING,
  lat                 FLOAT64,
  lng                 FLOAT64,
  cuisine             STRING,
  diet_vegan          STRING,
  diet_vegetarian     STRING,
  google_rating       FLOAT64,
  google_review_count INT64,
  price_level         INT64,    -- 0-4 (Google scale)
  opening_hours       STRING,
  website             STRING,
  phone               STRING,
  enriched_at         TIMESTAMP NOT NULL
)
PARTITION BY DATE(enriched_at)
OPTIONS (description = "OSM restaurants enriched with Google Places metadata");


-- ============================================================
-- Table 3: reviews_raw
-- Source: Google Places API (reviews per restaurant)
-- ============================================================
CREATE TABLE IF NOT EXISTS `veganre.vegan_recommend.reviews_raw` (
  review_id     STRING    NOT NULL,
  place_id      STRING    NOT NULL,
  osm_id        STRING,
  author_name   STRING,
  rating        INT64,    -- 1-5
  text          STRING,
  time_epoch    INT64,
  language      STRING,
  fetched_at    TIMESTAMP NOT NULL
)
PARTITION BY DATE(fetched_at)
OPTIONS (description = "Raw reviews from Google Places per restaurant");


-- ============================================================
-- Table 4: vegan_scores
-- Source: AI tagging pipeline (LLM analysis of reviews)
-- ============================================================
CREATE TABLE IF NOT EXISTS `veganre.vegan_recommend.vegan_scores` (
  osm_id            STRING    NOT NULL,
  place_id          STRING,
  name              STRING,
  vegan_score       FLOAT64,  -- 0.0–1.0 (confidence restaurant is vegan-friendly)
  vegan_type        STRING,   -- "fully_vegan" | "vegan_friendly" | "has_vegan_options" | "not_vegan"
  signature_dishes  JSON,     -- ["ramen", "burger", "tofu bowl"]
  diet_tags         JSON,     -- ["gluten-free", "high-protein", "raw"]
  ai_summary        STRING,   -- one-paragraph LLM summary
  review_count_used INT64,
  scored_at         TIMESTAMP NOT NULL
)
PARTITION BY DATE(scored_at)
OPTIONS (description = "AI-generated vegan scores and tags per restaurant");


-- ============================================================
-- Table 5: restaurants_final  (main query table)
-- Materialized view joining enriched + vegan_scores
-- ============================================================
CREATE MATERIALIZED VIEW IF NOT EXISTS `veganre.vegan_recommend.restaurants_final`
OPTIONS (enable_refresh = true, refresh_interval_minutes = 720)
AS
SELECT
  e.osm_id,
  e.place_id,
  e.name,
  e.lat,
  e.lng,
  e.cuisine,
  e.google_rating,
  e.google_review_count,
  e.price_level,
  e.opening_hours,
  e.website,
  v.vegan_score,
  v.vegan_type,
  v.signature_dishes,
  v.diet_tags,
  v.ai_summary,
  -- composite rank score (used by ranking engine)
  ROUND(
    (v.vegan_score       * 0.40) +
    (e.google_rating / 5 * 0.30) +
    (LEAST(e.google_review_count, 500) / 500 * 0.20) +
    (CASE e.price_level
       WHEN 0 THEN 0.10
       WHEN 1 THEN 0.10
       WHEN 2 THEN 0.07
       WHEN 3 THEN 0.04
       ELSE    0.02
     END)
  , 4) AS base_score
FROM `veganre.vegan_recommend.restaurants_enriched` e
INNER JOIN `veganre.vegan_recommend.vegan_scores` v
  USING (osm_id)
WHERE v.vegan_score >= 0.40;  -- exclude clearly non-vegan results
