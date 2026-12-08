"""
FoodPlate Vision - Application Configuration

Uses pydantic-settings so every field can be overridden by environment
variables.  The module exposes a single ``settings`` singleton that the
rest of the application imports.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Annotated

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All application settings. Environment variables override defaults."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ------------------------------------------------------------------
    # MongoDB
    # ------------------------------------------------------------------
    mongodb_uri: str = Field(
        default="mongodb://localhost:27017",
        alias="MONGODB_URI",
        validation_alias="MONGODB_URI",
    )
    mongo_db_name: str = Field(
        default="foodplate_vision",
        alias="MONGO_DB_NAME",
        validation_alias="MONGO_DB_NAME",
    )

    # ------------------------------------------------------------------
    # App metadata
    # ------------------------------------------------------------------
    app_name: str = "foodplate-vision"
    app_version: str = "0.4.0"
    app_title: str = "FoodPlate Vision API"
    app_description: str = "Food computer-vision and nutrition analysis backend."

    # ------------------------------------------------------------------
    # CORS
    # ------------------------------------------------------------------
    cors_origins: list[str] = Field(
        default=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "https://foodplate-vision-oz6t.vercel.app",
        ],
        alias="CORS_ORIGINS",
        validation_alias="CORS_ORIGINS",
    )
    cors_origin_regex: str | None = Field(
        default=r"^https://.*\.vercel\.app$",
        alias="CORS_ORIGIN_REGEX",
        validation_alias="CORS_ORIGIN_REGEX",
    )

    # ------------------------------------------------------------------
    # Detection settings
    # ------------------------------------------------------------------
    detector_backend: str = Field(
        default="auto",
        alias="DETECTOR_BACKEND",
        validation_alias="DETECTOR_BACKEND",
    )
    confidence_threshold: float = Field(
        default=0.6,
        alias="CONFIDENCE_THRESHOLD",
        validation_alias="CONFIDENCE_THRESHOLD",
    )

    # ------------------------------------------------------------------
    # Vision LLM / AI API settings
    # ------------------------------------------------------------------
    gemini_api_key: str = Field(
        default="",
        alias="GEMINI_API_KEY",
        validation_alias="GEMINI_API_KEY",
    )
    gemini_vision_model: str = Field(
        default="gemini-2.5-flash",
        alias="GEMINI_VISION_MODEL",
        validation_alias="GEMINI_VISION_MODEL",
    )
    groq_api_key: str = Field(
        default="",
        alias="GROQ_API_KEY",
        validation_alias="GROQ_API_KEY",
    )
    groq_model: str = Field(
        default="llama-3.3-70b-versatile",
        alias="GROQ_MODEL",
        validation_alias="GROQ_MODEL",
    )

    # ------------------------------------------------------------------
    # Upload limits & allowed MIME types
    # ------------------------------------------------------------------
    max_upload_size: int = 10 * 1024 * 1024  # 10 MB

    allowed_content_types: dict[str, str] = {
        "image/jpeg": "jpg",
        "image/jpg": "jpg",
        "image/png": "png",
        "image/webp": "webp",
    }

    # ------------------------------------------------------------------
    # Paths  (computed after model init)
    # ------------------------------------------------------------------
    @property
    def BASE_DIR(self) -> Path:
        return Path(__file__).resolve().parent.parent  # backend/

    @property
    def STORAGE_DIR(self) -> Path:
        if os.environ.get("VERCEL"):
            return Path("/tmp/foodplate_vision/storage")
        return self.BASE_DIR / "storage"

    @property
    def UPLOADS_DIR(self) -> Path:
        path = self.STORAGE_DIR / "uploads"
        path.mkdir(parents=True, exist_ok=True)
        return path


# Single shared settings instance
settings = Settings()
