"""
FastAPI service — wraps the CrewAI recommendation crew.
"""

from dataclasses import asdict
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from agents.crew import run_recommendation
from ranking.engine import UserPreferences, rank, _mock_restaurants

app = FastAPI(title="Vegan Recommend API", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/recommend")
def recommend(
    lat: float = Query(..., description="User latitude"),
    lng: float = Query(..., description="User longitude"),
    query: str = Query("vegan restaurant nearby", description="Free-text intent"),
    max_distance_km: float = Query(2.0),
    diet_tags: str = Query("", description="Comma-separated: high-protein,gluten-free,..."),
    cuisine: str = Query(""),
    max_price_level: int = Query(4, ge=0, le=4),
    use_crew: bool = Query(True, description="Use CrewAI multi-agent pipeline"),
) -> JSONResponse:

    prefs = UserPreferences(
        lat=lat, lng=lng,
        max_distance_km=max_distance_km,
        diet_tags=[t.strip() for t in diet_tags.split(",") if t.strip()],
        cuisine=cuisine or None,
        max_price_level=max_price_level,
    )
    restaurants = rank(prefs, limit=10)
    restaurants_data = [asdict(r) for r in restaurants]

    agent_reply = None
    if use_crew:
        try:
            agent_reply = run_recommendation(query, lat, lng)
        except Exception as e:
            print(f"[crew error] {type(e).__name__}: {e}")

    return JSONResponse({
        "query": query,
        "agent_reply": agent_reply,
        "restaurants": restaurants_data,
    })


@app.get("/health")
def health():
    return {"status": "ok"}
