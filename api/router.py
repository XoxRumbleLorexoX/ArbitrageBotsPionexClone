"""Primary API routes for orchestrating strategies and platform services."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.exc import NoResultFound

from api.schemas import (
    ApprovalRecordSchema,
    ApprovalRequest,
    ApprovalResponse,
    HealthResponse,
    StrategyConfig,
    StrategyControlResponse,
    StrategyEventPayload,
    StrategyInstanceSchema,
    StrategyListResponse,
    StrategyMetrics,
)
from api.security import require_api_key
from api.state import get_strategy_service
from observability.metrics import ACTIVE_STRATEGIES, STRATEGY_STARTS
from services.strategies import StrategyService

router = APIRouter(tags=["control"])


def _iso(dt: datetime | None) -> str | None:
    return dt.isoformat() if dt else None


def _serialize_metrics(metrics: dict | None) -> StrategyMetrics | None:
    if not metrics:
        return None
    try:
        return StrategyMetrics.model_validate(metrics)
    except Exception:  # noqa: BLE001
        sanitized = {k: v for k, v in metrics.items() if isinstance(v, (int, float, str))}
        return StrategyMetrics.model_validate(sanitized)


def _serialize_instance(instance) -> StrategyInstanceSchema:
    return StrategyInstanceSchema(
        id=str(instance.id),
        name=instance.name,
        symbol=instance.symbol,
        venue=instance.venue,
        enabled=instance.enabled,
        status=instance.status,
        config_path=instance.config_path,
        created_at=_iso(instance.created_at),
        updated_at=_iso(instance.updated_at),
        started_at=_iso(instance.started_at),
        stopped_at=_iso(instance.stopped_at),
        last_heartbeat=_iso(instance.last_heartbeat),
        metrics=_serialize_metrics(instance.metrics),
        error_message=instance.error_message,
    )


@router.get("/health", response_model=HealthResponse)
async def healthcheck() -> HealthResponse:
    """Return a basic service health payload."""
    return HealthResponse(status="ok")


@router.get("/strategies", response_model=StrategyListResponse)
async def list_strategies(
    service: StrategyService = Depends(get_strategy_service),
) -> StrategyListResponse:
    """Return all known strategies along with aggregate counts."""
    items = await service.list_instances()
    counts = await service.aggregate_counts()
    ACTIVE_STRATEGIES.set(counts["running"])
    return StrategyListResponse(
        items=[_serialize_instance(item) for item in items],
        total=counts["total"],
        running=counts["running"],
    )


@router.get("/strategies/{strategy_id}", response_model=StrategyInstanceSchema)
async def get_strategy(
    strategy_id: str,
    service: StrategyService = Depends(get_strategy_service),
) -> StrategyInstanceSchema:
    """Return the detail payload for a specific strategy instance."""
    try:
        instance = await service.get_instance(strategy_id)
    except NoResultFound as exc:  # pragma: no cover - defensive
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return _serialize_instance(instance)


@router.get(
    "/strategies/{strategy_id}/events",
    response_model=list[StrategyEventPayload],
)
async def list_strategy_events(
    strategy_id: str,
    limit: int = Query(default=50, ge=1, le=500),
    service: StrategyService = Depends(get_strategy_service),
) -> list[StrategyEventPayload]:
    """Return the recent events associated with a strategy."""
    events = await service.list_events(strategy_id, limit=limit)
    return [
        StrategyEventPayload(
            id=event.id,
            created_at=_iso(event.created_at),
            level=event.level,
            message=event.message,
            payload=event.payload,
        )
        for event in events
    ]


@router.post(
    "/strategies/start",
    response_model=StrategyControlResponse,
    dependencies=[Depends(require_api_key)],
)
async def start_strategy(
    payload: StrategyConfig,
    service: StrategyService = Depends(get_strategy_service),
) -> StrategyControlResponse:
    """Start a strategy with the provided configuration."""
    instance, created = await service.start_strategy(payload)
    if not created:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Strategy already running",
        )
    await service.session.commit()
    STRATEGY_STARTS.inc()
    counts = await service.aggregate_counts()
    ACTIVE_STRATEGIES.set(counts["running"])
    return StrategyControlResponse(
        message="Strategy accepted for execution",
        instance=_serialize_instance(instance),
    )


@router.post(
    "/strategies/stop",
    response_model=StrategyControlResponse,
    dependencies=[Depends(require_api_key)],
)
async def stop_strategy(
    payload: StrategyConfig,
    service: StrategyService = Depends(get_strategy_service),
) -> StrategyControlResponse:
    """Stop a running strategy."""
    instance = await service.stop_strategy(payload)
    if not instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Strategy not running",
        )
    await service.session.commit()
    counts = await service.aggregate_counts()
    ACTIVE_STRATEGIES.set(counts["running"])
    return StrategyControlResponse(
        message="Strategy stop queued",
        instance=_serialize_instance(instance),
    )


@router.post(
    "/approvals",
    response_model=ApprovalResponse,
    dependencies=[Depends(require_api_key)],
)
async def submit_approval(
    payload: ApprovalRequest,
    service: StrategyService = Depends(get_strategy_service),
) -> ApprovalResponse:
    """Record an approval decision for a pending high-risk action."""
    record = await service.record_approval(payload.model_dump())
    await service.session.commit()
    return ApprovalResponse(approved=record.approved, reference=record.reference)


@router.get(
    "/approvals",
    response_model=list[ApprovalRecordSchema],
)
async def list_approvals(
    service: StrategyService = Depends(get_strategy_service),
) -> list[ApprovalRecordSchema]:
    """Expose captured approvals for auditability."""
    records = await service.list_approvals()
    return [
        ApprovalRecordSchema(
            id=record.id,
            reference=record.reference,
            action=record.action,
            approved=record.approved,
            approver=record.approver,
            created_at=_iso(record.created_at),
        )
        for record in records
    ]
