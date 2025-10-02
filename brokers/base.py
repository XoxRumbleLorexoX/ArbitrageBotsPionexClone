"""Broker interface definitions and helper utilities."""
from __future__ import annotations

from typing import Protocol


class BrokerClient(Protocol):
    """Interface required from broker connectors."""

    async def place_order(self, symbol: str, side: str, size: float, price: float) -> str:
        """Submit an order and return the broker generated identifier."""

    async def cancel_order(self, order_id: str) -> None:
        """Cancel an existing order."""

    async def get_prices(self, symbol: str) -> dict[str, float]:
        """Return a mapping of bid/ask prices."""

    async def get_positions(self) -> list[dict[str, float]]:
        """Return the current open positions."""
