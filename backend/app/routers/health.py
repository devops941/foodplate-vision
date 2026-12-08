"""
FoodPlate Vision - Health Router

GET /api/health  ->  {"status":"ok","service":"foodplate-vision","version":"0.2.0"}
"""
from __future__ import annotations

from fastapi import APIRouter

from app.config import settings
from app.schemas import HealthResponse

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check",
    description=(
        "Returns service status, name, and version. "
        "Use to verify the API is reachable."
    ),
)
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
    )
