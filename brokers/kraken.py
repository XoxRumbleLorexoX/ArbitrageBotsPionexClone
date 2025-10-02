"""Placeholder Kraken connector implementing the broker interface."""
from __future__ import annotations

import asyncio
from typing import Any

from brokers.base import BrokerClient


class KrakenClient(BrokerClient):
    """Stub implementation for Kraken REST functionality."""

    async def place_order(self, symbol: str, side: str, size: float, price: float) -> str:
        await asyncio.sleep(0)
        return f"kraken-{symbol}-{side}"

    async def cancel_order(self, order_id: str) -> None:
        await asyncio.sleep(0)

    async def get_prices(self, symbol: str) -> dict[str, float]:
        await asyncio.sleep(0)
        return {"bid": 1.0, "ask": 1.001}

    async def get_positions(self) -> list[dict[str, Any]]:
        await asyncio.sleep(0)
        return []
