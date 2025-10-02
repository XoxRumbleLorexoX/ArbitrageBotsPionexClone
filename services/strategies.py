"""Strategy orchestration service encapsulating persistence and lifecycle flows."""
from __future__ import annotations

from datetime import datetime, timezone
import uuid
from typing import Sequence

from sqlalchemy import Select, and_, func, select
from sqlalchemy.exc import NoResultFound
from sqlalchemy.ext.asyncio import AsyncSession

from api.schemas import StrategyConfig
from database.models import (
    ApprovalRecord,
    StrategyEvent,
    StrategyInstance,
    StrategyStatus,
    StrategyType,
)


class StrategyService:
    """Coordinates lifecycle operations for strategies."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_instances(self) -> Sequence[StrategyInstance]:
        stmt: Select[tuple[StrategyInstance]] = select(StrategyInstance).order_by(
            StrategyInstance.created_at.desc()
        )
        res = await self.session.execute(stmt)
        return res.scalars().all()

    async def get_instance(self, instance_id: str) -> StrategyInstance:
        identifier = uuid.UUID(str(instance_id))
        stmt = select(StrategyInstance).where(StrategyInstance.id == identifier)
        res = await self.session.execute(stmt)
        instance = res.scalars().first()
        if not instance:
            raise NoResultFound(f"Strategy {instance_id} not found")
        return instance

    async def find_active_instance(self, config: StrategyConfig) -> StrategyInstance | None:
        stmt = select(StrategyInstance).where(
            and_(
                StrategyInstance.name == config.name,
                StrategyInstance.symbol == config.symbol,
                StrategyInstance.venue == config.venue,
                StrategyInstance.status.in_(
                    [StrategyStatus.PENDING, StrategyStatus.RUNNING]
                ),
            )
        )
        res = await self.session.execute(stmt)
        return res.scalars().first()

    async def start_strategy(
        self, config: StrategyConfig
    ) -> tuple[StrategyInstance, bool]:
        existing = await self.find_active_instance(config)
        if existing:
            return existing, False

        instance = StrategyInstance(
            name=config.name,
            symbol=config.symbol,
            venue=config.venue,
            enabled=config.enabled,
            config_path=config.config_path,
            status=StrategyStatus.PENDING,
            metrics={"realised_pnl": 0.0, "unrealised_pnl": 0.0},
        )
        self.session.add(instance)
        await self.session.flush()
        await self._record_event(
            instance,
            message="Strategy registered and awaiting execution.",
            payload={"config_path": config.config_path},
        )
        return instance, True

    async def stop_strategy(self, config: StrategyConfig) -> StrategyInstance | None:
        stmt = select(StrategyInstance).where(
            and_(
                StrategyInstance.name == config.name,
                StrategyInstance.symbol == config.symbol,
                StrategyInstance.venue == config.venue,
                StrategyInstance.status.in_(
                    [StrategyStatus.PENDING, StrategyStatus.RUNNING]
                ),
            )
        ).order_by(StrategyInstance.created_at.desc())
        res = await self.session.execute(stmt)
        instance = res.scalars().first()
        if not instance:
            return None

        now = datetime.now(timezone.utc)
        instance.status = StrategyStatus.STOPPED
        instance.stopped_at = now
        instance.last_heartbeat = now
        await self._record_event(
            instance,
            level="warning",
            message="Strategy stop requested via API",
        )
        return instance

    async def mark_running(
        self,
        instance_id: str,
        metrics: dict | None = None,
        heartbeat: bool = True,
    ) -> StrategyInstance:
        instance = await self.get_instance(instance_id)
        now = datetime.now(timezone.utc)
        instance.status = StrategyStatus.RUNNING
        if instance.started_at is None:
            instance.started_at = now
        if heartbeat:
            instance.last_heartbeat = now
        if metrics:
            instance.metrics = {**(instance.metrics or {}), **metrics}
        return instance

    async def mark_completed(
        self, instance_id: str, metrics: dict | None = None
    ) -> StrategyInstance:
        instance = await self.get_instance(instance_id)
        now = datetime.now(timezone.utc)
        instance.status = StrategyStatus.COMPLETED
        instance.stopped_at = now
        instance.last_heartbeat = now
        if metrics:
            instance.metrics = {**(instance.metrics or {}), **metrics}
        await self._record_event(
            instance,
            level="info",
            message="Strategy run completed",
        )
        return instance

    async def mark_failed(
        self, instance_id: str, error: str, metrics: dict | None = None
    ) -> StrategyInstance:
        instance = await self.get_instance(instance_id)
        now = datetime.now(timezone.utc)
        instance.status = StrategyStatus.FAILED
        instance.stopped_at = now
        instance.last_heartbeat = now
        instance.error_message = error
        if metrics:
            instance.metrics = {**(instance.metrics or {}), **metrics}
        await self._record_event(
            instance,
            level="error",
            message="Strategy run failed",
            payload={"error": error},
        )
        return instance

    async def _record_event(
        self,
        instance: StrategyInstance,
        *,
        level: str = "info",
        message: str,
        payload: dict | None = None,
    ) -> StrategyEvent:
        event = StrategyEvent(
            strategy_id=instance.id,
            level=level,
            message=message,
            payload=payload,
        )
        self.session.add(event)
        return event

    async def record_approval(self, request: dict) -> ApprovalRecord:
        record = ApprovalRecord(**request)
        self.session.add(record)
        return record

    async def list_approvals(self) -> Sequence[ApprovalRecord]:
        stmt = select(ApprovalRecord).order_by(ApprovalRecord.created_at.desc())
        res = await self.session.execute(stmt)
        return res.scalars().all()

    async def append_event(
        self,
        instance_id: str,
        *,
        level: str = "info",
        message: str,
        payload: dict | None = None,
    ) -> StrategyEvent:
        instance = await self.get_instance(instance_id)
        event = await self._record_event(
            instance,
            level=level,
            message=message,
            payload=payload,
        )
        return event

    async def list_events(
        self, instance_id: str, limit: int = 100
    ) -> Sequence[StrategyEvent]:
        identifier = uuid.UUID(str(instance_id))
        stmt = (
            select(StrategyEvent)
            .where(StrategyEvent.strategy_id == identifier)
            .order_by(StrategyEvent.created_at.desc())
            .limit(limit)
        )
        res = await self.session.execute(stmt)
        return res.scalars().all()

    async def aggregate_counts(self) -> dict[str, int]:
        total_stmt = select(func.count(StrategyInstance.id))
        running_stmt = select(func.count(StrategyInstance.id)).where(
            StrategyInstance.status == StrategyStatus.RUNNING
        )
        total_res = await self.session.execute(total_stmt)
        running_res = await self.session.execute(running_stmt)
        total = total_res.scalar_one()
        running = running_res.scalar_one()
        return {"total": int(total or 0), "running": int(running or 0)}
