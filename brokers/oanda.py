"""OANDA FX connector for price and order management."""
from __future__ import annotations

import os
from typing import Any

import httpx

from brokers.base import BrokerClient


class OandaClient(BrokerClient):
    """Lightweight async wrapper around the OANDA REST API."""

    def __init__(self, api_key: str | None = None, account_id: str | None = None):
        self.api_key = api_key or os.getenv("OANDA_API_KEY", "demo")
        self.account_id = account_id or os.getenv("OANDA_ACCOUNT_ID", "DEMO")
        environment = os.getenv("OANDA_ENVIRONMENT", "practice")
        domain = "api-fxpractice.oanda.com" if environment == "practice" else "api-fxtrade.oanda.com"
        self.base_url = f"https://{domain}/v3"
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            timeout=10.0,
        )

    async def place_order(self, symbol: str, side: str, size: float, price: float) -> str:
        payload: dict[str, Any] = {
            "order": {
                "units": str(size if side == "buy" else -size),
                "instrument": symbol,
                "type": "LIMIT",
                "price": str(price),
            }
        }
        response = await self._client.post(f"/accounts/{self.account_id}/orders", json=payload)
        response.raise_for_status()
        data = response.json()
        return data["orderCreateTransaction"]["id"]

    async def cancel_order(self, order_id: str) -> None:
        await self._client.put(
            f"/accounts/{self.account_id}/orders/{order_id}/cancel"
        )

    async def get_prices(self, symbol: str) -> dict[str, float]:
        response = await self._client.get("/pricing", params={"instruments": symbol})
        response.raise_for_status()
        price = response.json()["prices"][0]
        return {"bid": float(price["closeoutBid"]), "ask": float(price["closeoutAsk"])}

    async def get_positions(self) -> list[dict[str, float]]:
        response = await self._client.get(f"/accounts/{self.account_id}/openPositions")
        response.raise_for_status()
        data = response.json().get("positions", [])
        return [
            {
                "instrument": item["instrument"],
                "long": float(item["long"]["units"]),
                "short": float(item["short"]["units"]),
            }
            for item in data
        ]

    async def close(self) -> None:
        await self._client.aclose()
