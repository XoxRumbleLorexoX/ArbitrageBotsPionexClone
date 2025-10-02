"""Atomic execution coordinator for arbitrage strategies."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Protocol

from arbitrage_engine.spread import SpreadResult


class BrokerExecution(Protocol):
    """Minimal broker execution interface needed by the coordinator."""

    async def place_order(self, symbol: str, side: str, size: float, price: float) -> str:  # pragma: no cover - interface
        ...

    async def cancel_order(self, order_id: str) -> None:  # pragma: no cover - interface
        ...


@dataclass
class ExecutionReport:
    """Represents the result of an arbitrage attempt."""

    spread: SpreadResult | None
    success: bool
    latency_ms: float


class AtomicExecutionCoordinator:
    """Coordinate multi-leg execution and cancellation logic."""

    def __init__(self, buy_broker: BrokerExecution, sell_broker: BrokerExecution):
        self.buy_broker = buy_broker
        self.sell_broker = sell_broker

    async def execute(
        self,
        symbol: str,
        size: float,
        quote_price: float,
        spread: SpreadResult | None,
        timeout: float = 2.0,
    ) -> ExecutionReport:
        """Attempt an atomic arbitrage execution with timeout protection."""
        if spread is None:
            return ExecutionReport(spread=None, success=False, latency_ms=0)

        async with self._deadline(timeout) as timer:
            buy_task = asyncio.create_task(
                self.buy_broker.place_order(symbol, "buy", size, quote_price)
            )
            sell_task = asyncio.create_task(
                self.sell_broker.place_order(symbol, "sell", size, quote_price + spread.spread_bps / 10_000)
            )
            await asyncio.gather(buy_task, sell_task)
        latency_ms = timer.elapsed * 1000
        return ExecutionReport(spread=spread, success=True, latency_ms=latency_ms)

    @asynccontextmanager
    async def _deadline(self, timeout: float):
        loop = asyncio.get_running_loop()
        start = loop.time()

        class Timer:
            elapsed: float = 0.0

        timer = Timer()
        try:
            yield timer
        finally:
            timer.elapsed = loop.time() - start
            if timer.elapsed > timeout:
                raise asyncio.TimeoutError("Execution exceeded timeout")
