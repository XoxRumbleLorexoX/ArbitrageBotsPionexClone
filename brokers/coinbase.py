"""Placeholder Coinbase connector implementing the broker interface."""
from __future__ import annotations

import asyncio
from typing import Any

from brokers.base import BrokerClient


class CoinbaseClient(BrokerClient):
    """Stub implementation for Coinbase Advanced Trade."""

    async def place_order(self, symbol: str, side: str, size: float, price: float) -> str:
        await asyncio.sleep(0)
        return f"coinbase-{symbol}-{side}"

    async def cancel_order(self, order_id: str) -> None:
        await asyncio.sleep(0)

    async def get_prices(self, symbol: str) -> dict[str, float]:
        await asyncio.sleep(0)
        return {"bid": 1.0, "ask": 1.002}

    async def get_positions(self) -> list[dict[str, Any]]:
        await asyncio.sleep(0)
        return []
