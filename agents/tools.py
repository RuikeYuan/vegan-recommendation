"""
Custom CrewAI tools that agents can call.
"""

import json
from dataclasses import asdict

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from ranking.engine import UserPreferences, rank


class RestaurantQueryInput(BaseModel):
    lat: float = Field(description="User latitude")
    lng: float = Field(description="User longitude")
    max_distance_km: float = Field(default=50.0, description="Search radius in km")
    diet_tags: list[str] = Field(
        default_factory=list,
        description="Diet requirements e.g. ['high-protein', 'gluten-free', 'oil-free']",
    )
    cuisine: str | None = Field(default=None, description="Cuisine type e.g. 'japanese', 'italian'")
    max_price_level: int = Field(default=4, description="Max price level 0-4 (4=any)")


class QueryRestaurantsTool(BaseTool):
    name: str = "query_restaurants"
    description: str = (
        "Search vegan restaurants in the database. "
        "Returns a ranked JSON list of restaurants with vegan_score, rating, "
        "distance, signature_dishes, diet_tags, and ai_summary."
    )
    args_schema: type[BaseModel] = RestaurantQueryInput

    def _run(
        self,
        lat: float,
        lng: float,
        max_distance_km: float = 2.0,
        diet_tags: list[str] | None = None,
        cuisine: str | None = None,
        max_price_level: int = 4,
    ) -> str:
        prefs = UserPreferences(
            lat=lat,
            lng=lng,
            max_distance_km=max_distance_km,
            diet_tags=diet_tags or [],
            cuisine=cuisine,
            max_price_level=max_price_level,
        )
        restaurants = rank(prefs, limit=10)
        if not restaurants:
            return json.dumps({"results": [], "message": "No vegan restaurants found nearby."})
        return json.dumps({"results": [asdict(r) for r in restaurants]}, indent=2)
