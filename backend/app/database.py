"""
FoodPlate Vision - Database Initialisation

Uses Motor (async MongoDB driver) wrapped by Beanie ODM.

Exposes:
  init_db()   — call on app startup; initialises Beanie with document models.
  close_db()  — call on app shutdown; closes the Motor client.
  get_client() — returns the shared AsyncIOMotorClient.

Motor connects lazily, so init_db() will NOT block even if MongoDB is
unreachable at startup.  init_beanie() does execute a lightweight handshake;
we wrap it so a temporary Mongo outage produces a warning instead of crashing
the process.  Image endpoints will surface errors naturally if Mongo is down.
"""
from __future__ import annotations

import logging

from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient

from app.config import settings

logger = logging.getLogger(__name__)

# Module-level shared client — initialised by init_db()
_client: AsyncIOMotorClient | None = None


def get_client() -> AsyncIOMotorClient:
    """Return the shared Motor client (raises if init_db() was not called)."""
    if _client is None:
        raise RuntimeError("Database not initialised — call init_db() first.")
    return _client


async def init_db() -> None:
    """
    Create the Motor client and initialise Beanie.

    Wrapped in try/except so a momentary MongoDB outage during startup does
    not crash the process.  The health endpoint stays reachable; image
    endpoints will error until Mongo becomes available.
    """
    global _client

    # Import here to avoid circular imports at module load time
    from app.models import (
        EvaluationRun,
        FoodComposition,
        ImageAsset,
        RdaReferenceTable,
        UserProfile,
    )

    _client = AsyncIOMotorClient(settings.mongodb_uri)
    try:
        await init_beanie(
            database=_client[settings.mongo_db_name],
            document_models=[
                ImageAsset,
                FoodComposition,
                RdaReferenceTable,
                UserProfile,
                EvaluationRun,
            ],
        )
        logger.info(
            "Beanie initialised: %s / %s",
            settings.mongodb_uri,
            settings.mongo_db_name,
        )
    except Exception as exc:  # pragma: no cover
        logger.warning(
            "Beanie init failed (is MongoDB running?): %s — image endpoints "
            "will be unavailable until MongoDB is reachable.",
            exc,
        )


async def close_db() -> None:
    """Close the Motor client on application shutdown."""
    global _client
    if _client is not None:
        _client.close()
        _client = None
        logger.info("MongoDB connection closed.")
