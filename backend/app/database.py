"""MongoDB connection management.

Owns the single Motor client used by the whole application. The client is
created at app startup via `connect_to_mongo()` and closed at shutdown via
`close_mongo_connection()`. Request handlers should obtain the database via
`get_db()`.
"""

from __future__ import annotations

import logging
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo.errors import ConnectionFailure

from app.config import get_settings

logger = logging.getLogger(__name__)


class _MongoState:
    """Module-level holder for the singleton Motor client and database."""

    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None


_state = _MongoState()


async def connect_to_mongo() -> None:
    """Open the Motor client and verify the connection works.

    Called once at application startup.
    """
    settings = get_settings()

    logger.info("Connecting to MongoDB (db=%s)...", settings.mongodb_db)
    client = AsyncIOMotorClient(
        settings.mongodb_uri,
        serverSelectionTimeoutMS=5_000,
    )

    # Force a round-trip to confirm credentials/network are working.
    # Without this, a bad URI would only surface on the first real query.
    try:
        await client.admin.command("ping")
    except ConnectionFailure as exc:
        logger.error("MongoDB ping failed: %s", exc)
        client.close()
        raise

    _state.client = client
    _state.db = client[settings.mongodb_db]

    await _ensure_indexes(_state.db)
    logger.info("MongoDB connected and indexes ensured.")


async def close_mongo_connection() -> None:
    """Close the Motor client. Called once at application shutdown."""
    if _state.client is not None:
        logger.info("Closing MongoDB connection...")
        _state.client.close()
        _state.client = None
        _state.db = None


def get_db() -> AsyncIOMotorDatabase:
    """Return the active database handle.

    Raises RuntimeError if called before `connect_to_mongo()` has run.
    """
    if _state.db is None:
        raise RuntimeError(
            "Database is not initialized. "
            "Did the application's lifespan run?"
        )
    return _state.db


async def _ensure_indexes(db: AsyncIOMotorDatabase) -> None:
    """Create the indexes that all queries assume exist.

    Safe to call on every startup: MongoDB skips index creation if an
    equivalent index is already present.
    """
    await db.urls.create_index("short_code", unique=True, name="uniq_short_code")
    await db.urls.create_index([("created_at", -1)], name="created_at_desc")

    await db.clicks.create_index(
        [("url_id", 1), ("clicked_at", -1)],
        name="url_id_clicked_at",
    )
    await db.clicks.create_index(
        [("short_code", 1), ("clicked_at", -1)],
        name="short_code_clicked_at",
    )
    await db.clicks.create_index([("clicked_at", -1)], name="clicked_at_desc")
