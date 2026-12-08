"""
FoodPlate Vision - Seed Script for Food Composition Database (Module 3.5)

Seeds MongoDB's `food_composition` collection with >= 150 foods from
`app/vision/nutrition_db.json` (sourced from IFCT 2017 NIN and USDA FDC).

Usage (from backend/):
    python -m scripts.seed_nutrition
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

from app import database
from app.models import FoodComposition, RdaReferenceTable

_NUTRITION_DB_PATH = (
    Path(__file__).resolve().parent.parent / "app" / "vision" / "nutrition_db.json"
)
_RDA_DB_PATH = (
    Path(__file__).resolve().parent.parent / "app" / "vision" / "rda_reference_tables.json"
)


def load_nutrition_seed_data() -> list[dict]:
    """Load the 150+ food composition records from nutrition_db.json."""
    with _NUTRITION_DB_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


async def seed_food_composition() -> int:
    """Upsert all food composition entries into MongoDB. Returns count upserted."""
    entries = load_nutrition_seed_data()
    count = 0
    for entry in entries:
        existing = await FoodComposition.find_one(FoodComposition.name == entry["name"])
        if existing is None:
            doc = FoodComposition(**entry)
            await doc.insert()
        else:
            existing.display = entry["display"]
            existing.source = entry["source"]
            existing.food_code = entry["food_code"]
            existing.food_group = entry["food_group"]
            existing.per_100g = entry["per_100g"]
            await existing.save()
        count += 1
    return count


async def seed_rda_reference_tables() -> int:
    """Upsert ICMR-NIN 2020, WHO, and US DV reference tables into MongoDB."""
    with _RDA_DB_PATH.open("r", encoding="utf-8") as f:
        tables = json.load(f)
    count = 0
    for tbl in tables:
        existing = await RdaReferenceTable.find_one(RdaReferenceTable.code == tbl["code"])
        if existing is None:
            await RdaReferenceTable(**tbl).insert()
        else:
            existing.label = tbl["label"]
            existing.profiles = tbl["profiles"]
            existing.upper_limits = tbl["upper_limits"]
            await existing.save()
        count += 1
    return count


async def _main() -> None:
    await database.init_db()
    try:
        total = await seed_food_composition()
        rda_total = await seed_rda_reference_tables()
        print(
            f"Seeded {total} food composition entries and {rda_total} RDA tables into MongoDB."
        )
    finally:
        await database.close_db()


if __name__ == "__main__":
    asyncio.run(_main())
