"""
FoodPlate Vision - pytest fixtures

All fixtures use mongomock-motor so the test suite requires NO live MongoDB.

The ``beanie_db`` fixture initialises Beanie against a mock in-memory client.
The ``client`` fixture wires up an httpx.AsyncClient over the FastAPI ASGI app
while patching ``database.init_db`` and ``database.close_db`` to no-ops so the
real Motor lifespan code is never called.
"""
from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from beanie import init_beanie
from httpx import ASGITransport, AsyncClient
from mongomock_motor import AsyncMongoMockClient

from app.main import app
from app.models import (
    EvaluationRun,
    FoodComposition,
    ImageAsset,
    RdaReferenceTable,
    UserProfile,
)


# ---------------------------------------------------------------------------
# Session-scoped event loop (required by pytest-asyncio for async fixtures)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def event_loop_policy():
    return asyncio.DefaultEventLoopPolicy()


# ---------------------------------------------------------------------------
# Beanie mock database fixture
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture
async def beanie_db():
    """
    Initialise Beanie against an in-memory mongomock-motor client.

    Yields the mock client.  After the test the client is simply discarded —
    mongomock-motor holds no real resources.
    """
    mock_client = AsyncMongoMockClient()
    await init_beanie(
        database=mock_client["test_foodplate"],
        document_models=[
            ImageAsset,
            FoodComposition,
            RdaReferenceTable,
            UserProfile,
            EvaluationRun,
        ],
    )
    yield mock_client


# ---------------------------------------------------------------------------
# httpx async client fixture (patches DB lifespan)
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture
async def client(beanie_db):
    """
    Async httpx test client over the FastAPI app.

    - ``database.init_db`` is patched to a no-op so the real Motor client is
      never created.
    - ``database.close_db`` is similarly patched.
    - Beanie is already wired to the mock DB via the ``beanie_db`` fixture.
    """
    with (
        patch("app.database.init_db", new=AsyncMock()),
        patch("app.database.close_db", new=AsyncMock()),
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as ac:
            yield ac
