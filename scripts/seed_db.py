"""Seed the PostgreSQL database with baseline reference data."""
from __future__ import annotations

import asyncio
import os
from typing import Iterable

import asyncpg

from dotenv import load_dotenv

load_dotenv()


ASYNC_DSN = "postgresql://{user}:{password}@{host}:{port}/{db}".format(
    user=os.getenv("POSTGRES_USER", "gridarb"),
    password=os.getenv("POSTGRES_PASSWORD", "gridarb"),
    host=os.getenv("POSTGRES_HOST", "localhost"),
    port=os.getenv("POSTGRES_PORT", "5432"),
    db=os.getenv("POSTGRES_DB", "gridarb"),
)


async def seed(conn: asyncpg.Connection) -> None:
    """Insert reference symbols."""
    await conn.execute(
        """
        CREATE TABLE IF NOT EXISTS symbols (
            symbol TEXT PRIMARY KEY,
            description TEXT
        )
        """
    )
    records: Iterable[tuple[str, str]] = [
        ("EUR_USD", "Euro vs US Dollar"),
        ("GBP_USD", "British Pound vs US Dollar"),
        ("USD_JPY", "US Dollar vs Japanese Yen"),
    ]
    for symbol, description in records:
        await conn.execute(
            "INSERT INTO symbols(symbol, description) VALUES($1, $2) ON CONFLICT (symbol) DO NOTHING",
            symbol,
            description,
        )


async def main() -> None:
    conn = await asyncpg.connect(dsn=ASYNC_DSN)
    try:
        await seed(conn)
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
