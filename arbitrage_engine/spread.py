"""Arbitrage spread calculations."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional

from arbitrage_engine.aggregator import AggregatedPrice


@dataclass(slots=True)
class SpreadResult:
    """Outcome of a spread calculation."""

    venue_buy: str
    venue_sell: str
    spread_bps: float
    expected_profit: float


class SpreadCalculator:
    """Calculate cross-venue and triangular spreads."""

    def __init__(self, fee_bps: float = 2.0, slippage_bps: float = 1.0):
        self.fee_bps = fee_bps
        self.slippage_bps = slippage_bps

    def best_cross_venue_spread(
        self,
        symbol: str,
        prices: Iterable[AggregatedPrice],
        notional: float,
    ) -> Optional[SpreadResult]:
        """Find the best cross venue spread after fees and slippage."""
        books = list(prices)
        if len(books) < 2:
            return None
        best_bid = max(books, key=lambda b: b.bid)
        best_ask = min(books, key=lambda b: b.ask)
        raw_spread = best_bid.bid - best_ask.ask
        effective_spread = raw_spread - self._total_cost(best_bid.bid, best_ask.ask)
        if effective_spread <= 0:
            return None
        spread_bps = (effective_spread / best_ask.ask) * 10_000
        expected_profit = effective_spread * notional / best_ask.ask
        return SpreadResult(
            venue_buy=best_ask.venue,
            venue_sell=best_bid.venue,
            spread_bps=round(spread_bps, 4),
            expected_profit=round(expected_profit, 2),
        )

    def _total_cost(self, bid: float, ask: float) -> float:
        mid = (bid + ask) / 2
        total_bps = 2 * self.fee_bps + self.slippage_bps
        return mid * (total_bps / 10_000)
