"""
FoodPlate Vision - Daily & Weekly Nutrition Router (Module 3.7)

Endpoints:
  GET /api/nutrition/profile
  PUT /api/nutrition/profile
  GET /api/nutrition/daily?date=YYYY-MM-DD
  GET /api/nutrition/weekly?end_date=YYYY-MM-DD
"""
from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import APIRouter, Query
from fastapi.responses import Response

from app.schemas import (
    DailyNutritionResponse,
    UserProfileSchema,
    WeeklyNutritionResponse,
)
from app.services import daily_nutrition as daily_svc
from app.services import export as export_svc

router = APIRouter()


@router.get("/profile", response_model=UserProfileSchema)
async def get_profile() -> UserProfileSchema:
    prof = await daily_svc.get_or_create_profile()
    return UserProfileSchema(
        age_group=prof.age_group,
        sex=prof.sex,
        activity_level=prof.activity_level,
        diet_type=prof.diet_type,
        dietary_preferences=prof.dietary_preferences,
        reference_standard=prof.reference_standard,
    )


@router.put("/profile", response_model=UserProfileSchema)
async def update_profile(payload: UserProfileSchema) -> UserProfileSchema:
    prof = await daily_svc.get_or_create_profile()
    prof.age_group = payload.age_group
    prof.sex = payload.sex
    prof.activity_level = payload.activity_level
    prof.diet_type = payload.diet_type
    prof.dietary_preferences = payload.dietary_preferences
    prof.reference_standard = payload.reference_standard
    await prof.save()
    return payload


@router.get("/daily", response_model=DailyNutritionResponse)
async def get_daily_nutrition(
    date_str: str = Query(
        default_factory=lambda: date.today().isoformat(),
        alias="date",
        description="YYYY-MM-DD date to aggregate",
    ),
) -> DailyNutritionResponse:
    result = await daily_svc.compute_daily_nutrition(date_str)
    return DailyNutritionResponse(**result)


@router.get("/weekly", response_model=WeeklyNutritionResponse)
async def get_weekly_nutrition(
    end_date: str = Query(
        default_factory=lambda: date.today().isoformat(),
        description="YYYY-MM-DD end date of the 7-day window",
    ),
) -> WeeklyNutritionResponse:
    result = await daily_svc.compute_weekly_nutrition(end_date)
    return WeeklyNutritionResponse(**result)


@router.get("/export/daily", summary="Export daily nutrition report as CSV or PDF")
async def export_daily_report(
    date_str: str = Query(default_factory=lambda: date.today().isoformat(), alias="date"),
    format: Literal["csv", "pdf"] = Query(default="csv"),
) -> Response:
    daily = await daily_svc.compute_daily_nutrition(date_str)
    if format == "pdf":
        return Response(
            content=export_svc.export_daily_pdf(daily),
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="daily-{date_str}.pdf"'},
        )
    return Response(
        content=export_svc.export_daily_csv(daily),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="daily-{date_str}.csv"'},
    )


@router.get("/export/weekly", summary="Export weekly nutrition report as CSV or PDF")
async def export_weekly_report(
    end_date: str = Query(default_factory=lambda: date.today().isoformat()),
    format: Literal["csv", "pdf"] = Query(default="csv"),
) -> Response:
    weekly = await daily_svc.compute_weekly_nutrition(end_date)
    profile = await daily_svc.get_or_create_profile()
    _t, _ul, ref_info = await daily_svc.resolve_daily_targets(profile)
    if format == "pdf":
        return Response(
            content=export_svc.export_weekly_pdf(weekly, ref_info["label"]),
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="weekly-{end_date}.pdf"'},
        )
    return Response(
        content=export_svc.export_weekly_csv(weekly, ref_info["label"]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="weekly-{end_date}.csv"'},
    )
