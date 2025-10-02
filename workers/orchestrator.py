"""Background worker that nurtures strategy lifecycle events."""
from __future__ import annotations

import asyncio
import logging
import random
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from database.models import StrategyInstance, StrategyStatus
from database.session import async_session
from observability.metrics import ACTIVE_STRATEGIES, HEARTBEAT_LATENCY
from services.strategies import StrategyService

LOGGER = logging.getLogger(__name__)


class StrategyOrchestrator:
    """Simple orchestrator that simulates execution state transitions."""

    def __init__(self, session_factory: async_sessionmaker | None = None) -> None:
        self._session_factory = session_factory or async_session
        self._running = False
        self._tasks: list[asyncio.Task] = []

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._tasks = [
            asyncio.create_task(self._dispatch_loop(), name="strategy-dispatch"),
            asyncio.create_task(self._heartbeat_loop(), name="strategy-heartbeat"),
            asyncio.create_task(self._completion_loop(), name="strategy-complete"),
        ]
        LOGGER.info("Strategy orchestrator started")

    async def stop(self) -> None:
        if not self._running:
            return
        self._running = False
        for task in self._tasks:
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
        LOGGER.info("Strategy orchestrator stopped")

    async def _dispatch_loop(self) -> None:
        while self._running:
            try:
                async with self._session_factory() as session:
                    service = StrategyService(session)
                    stmt = select(StrategyInstance).where(
                        StrategyInstance.status == StrategyStatus.PENDING
                    )
                    res = await session.execute(stmt)
                    pending = res.scalars().all()
                    for instance in pending:
                        metrics = {
                            "realised_pnl": 0.0,
                            "unrealised_pnl": 0.0,
                            "avg_spread_bps": round(random.uniform(2, 12), 2),
                            "fills": 0,
                        }
                        await service.mark_running(str(instance.id), metrics=metrics)
                        await service.append_event(
                            str(instance.id),
                            message="Strategy moved to RUNNING state",
                            payload={"metrics": metrics},
                        )
                    if pending:
                        await session.commit()
            except Exception as exc:  # noqa: BLE001
                LOGGER.exception("Dispatch loop error: %s", exc)
            await asyncio.sleep(2)

    async def _heartbeat_loop(self) -> None:
        while self._running:
            try:
                async with self._session_factory() as session:
                    service = StrategyService(session)
                    stmt = select(StrategyInstance).where(
                        StrategyInstance.status == StrategyStatus.RUNNING
                    )
                    res = await session.execute(stmt)
                    running = res.scalars().all()
                    for instance in running:
                        baseline = instance.metrics or {}
                        realised = float(baseline.get("realised_pnl", 0.0))
                        unrealised = float(baseline.get("unrealised_pnl", 0.0))
                        bump = random.uniform(-0.5, 1.2)
                        drift = random.uniform(-0.3, 0.6)
                        metrics = {
                            "realised_pnl": round(realised + bump, 2),
                            "unrealised_pnl": round(unrealised + drift, 2),
                            "avg_spread_bps": baseline.get("avg_spread_bps"),
                            "fills": int(baseline.get("fills", 0)) + random.randint(0, 2),
                            "last_signal": random.choice(["long", "short", "rebalance"]),
                        }
                        await service.mark_running(
                            str(instance.id), metrics=metrics, heartbeat=True
                        )
                        if random.random() < 0.15:
                            await service.append_event(
                                str(instance.id),
                                level="info",
                                message="Heartbeat update",
                                payload={"metrics": metrics},
                            )
                        HEARTBEAT_LATENCY.observe(random.uniform(0.5, 5.0))
                    if running:
                        await session.commit()
                    ACTIVE_STRATEGIES.set(len(running))
            except Exception as exc:  # noqa: BLE001
                LOGGER.exception("Heartbeat loop error: %s", exc)
            await asyncio.sleep(5)

    async def _completion_loop(self) -> None:
        while self._running:
            try:
                async with self._session_factory() as session:
                    service = StrategyService(session)
                    stmt = select(StrategyInstance).where(
                        StrategyInstance.status == StrategyStatus.RUNNING
                    )
                    res = await session.execute(stmt)
                    running = res.scalars().all()
                    for instance in running:
                        if random.random() < 0.05:
                            outcome_metrics = {
                                "realised_pnl": round(
                                    float((instance.metrics or {}).get("realised_pnl", 0.0))
                                    + random.uniform(0.5, 1.5),
                                    2,
                                ),
                                "unrealised_pnl": 0.0,
                                "fills": int((instance.metrics or {}).get("fills", 0))
                                + random.randint(1, 3),
                            }
                            await service.mark_completed(
                                str(instance.id), metrics=outcome_metrics
                            )
                            await service.append_event(
                                str(instance.id),
                                level="success",
                                message="Strategy run completed successfully",
                                payload={"metrics": outcome_metrics},
                            )
                    if running:
                        await session.commit()
                    ACTIVE_STRATEGIES.set(len(running))
            except Exception as exc:  # noqa: BLE001
                LOGGER.exception("Completion loop error: %s", exc)
            await asyncio.sleep(10)
