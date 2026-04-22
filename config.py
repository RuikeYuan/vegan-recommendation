import os
from dotenv import load_dotenv
load_dotenv()

GOOGLE_PLACES_API_KEY = os.environ.get("GOOGLE_PLACES_API_KEY", "")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")

GCP_PROJECT_ID = os.environ.get("GCP_PROJECT_ID", "")
BQ_DATASET = "vegan_recommend"

CITY = "Amsterdam"
# Amsterdam bounding box: south, west, north, east
AMSTERDAM_BBOX = (52.278, 4.728, 52.431, 5.079)
