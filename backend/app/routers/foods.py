"""
FoodPlate Vision - Foods Router

Endpoints:
  GET /api/foods    Return the full 40-class food category list.
"""
from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Query

from app.schemas import (
    FoodClass,
    FoodClassList,
    FoodCompositionEntry,
    FoodCompositionListResponse,
    FoodSearchItem,
    FoodSearchResponse,
)
from app.services import nutrition as nutrition_svc
from app.services import portion as portion_svc
from app.vision import labels as labels_mod

router = APIRouter()


# ---------------------------------------------------------------------------
# GET /api/foods
# ---------------------------------------------------------------------------

@router.get(
    "",
    response_model=FoodClassList,
    summary="List all food classes",
    description=(
        "Returns the complete 40-class food category list with machine names, "
        "human-readable display labels, and hex colour codes."
    ),
)
async def list_food_classes() -> FoodClassList:
    classes = [FoodClass(**c) for c in labels_mod.get_classes()]
    return FoodClassList(classes=classes)


@router.get(
    "/search",
    response_model=FoodSearchResponse,
    summary="Search the food database with autocomplete",
    description=(
        "Searches across all 40 plate food classes and hidden/recipe ingredients "
        "(oils, ghee, sugar, butter, salt, sauces, spices, etc.)."
    ),
)
async def search_foods(
    q: str = Query(default="", max_length=100),
    kind: Literal["all", "plate", "hidden"] = Query(default="all"),
    limit: int = Query(default=20, ge=1, le=50),
) -> FoodSearchResponse:
    matches = labels_mod.search_food_database(query=q, kind=kind, limit=limit)
    return FoodSearchResponse(items=[FoodSearchItem(**m) for m in matches])


@router.get(
    "/portion-config",
    summary="Get portion estimation shape & calibration config",
    description=(
        "Returns plate diameter presets, reference object physical dimensions, "
        "shape category assumptions, and per-food density/weight defaults."
    ),
)
async def get_portion_config() -> dict[str, Any]:
    return portion_svc.get_portion_config()


@router.get(
    "/composition",
    response_model=FoodCompositionListResponse,
    summary="Query the seeded food composition database (IFCT 2017 / USDA FDC)",
    description="Returns per-100g food composition entries with source and food code.",
)
async def list_food_composition(
    q: str = Query(default="", max_length=100),
    limit: int = Query(default=25, ge=1, le=200),
) -> FoodCompositionListResponse:
    items = await nutrition_svc.search_composition_db(query=q, limit=limit)
    return FoodCompositionListResponse(
        items=[FoodCompositionEntry(**it) for it in items]
    )
