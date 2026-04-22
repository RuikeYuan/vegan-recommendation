"""
Master pipeline runner — execute all 3 steps in order.
Run from project root: python -m pipeline.run_pipeline
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from pipeline.fetch_osm import run as step1
from pipeline.enrich_google import run as step2
from ai.vegan_tagger import run as step3

if __name__ == "__main__":
    print("=== Step 1: Fetch OSM restaurants ===")
    step1()
    print("\n=== Step 2: Enrich with Google Places ===")
    step2()
    print("\n=== Step 3: AI vegan tagging ===")
    step3()
    print("\nPipeline complete.")
