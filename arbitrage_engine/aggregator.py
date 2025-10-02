"""Venue price aggregation helpers."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Protocol


class PriceSource(Protocol):
    """Interface for retrieving market data from a venue."""

    async def get_prices(self, symbol: str) -> Mapping[str, float]:
        """Return a mapping with keys bid and ask."""


@dataclass(slots=True)
class AggregatedPrice:
    """Represents the top of book for a venue."""

    venue: str
    bid: float
    ask: float


class PriceAggregator:
    """Aggregate prices across multiple venues."""

    def __init__(self, sources: Mapping[str, PriceSource]):
        self._sources = sources

    async def top_of_book(self, symbol: str) -> list[AggregatedPrice]:
        """Fetch best bid/ask from each registered venue."""
        result: list[AggregatedPrice] = []
        for venue, source in self._sources.items():
            prices = await source.get_prices(symbol)
            bid = prices.get("bid")
            ask = prices.get("ask")
            if bid is None or ask is None:
                continue
            result.append(AggregatedPrice(venue=venue, bid=bid, ask=ask))
        return sorted(result, key=lambda item: item.bid, reverse=True)
