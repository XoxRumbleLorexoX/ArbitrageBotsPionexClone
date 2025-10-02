"""Async SQLAlchemy session and engine helpers."""
from __future__ import annotations

import os
from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for ORM models."""


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://gridarb:gridarb@db:5432/gridarb",
)

async_engine = create_async_engine(DATABASE_URL, future=True, echo=False)
async_session: async_sessionmaker[AsyncSession] = async_sessionmaker(
    async_engine, expire_on_commit=False
)


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency to provide a scoped AsyncSession."""
    async with async_session() as session:
        yield session


async def init_db() -> None:
    """Create database tables if they do not yet exist."""
    # Import models for metadata registration.
    from . import models  # noqa: F401

    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
