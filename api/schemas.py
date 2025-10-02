"""Pydantic schemas for API payloads."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from database.models import StrategyStatus, StrategyType


class APIModel(BaseModel):
    """Base model enabling enum value serialisation."""

    model_config = ConfigDict(use_enum_values=True, populate_by_name=True)


class StrategyConfig(APIModel):
    """Configuration descriptor for a trading strategy."""

    name: StrategyType
    symbol: str = Field(..., example="EUR_USD")
    venue: str = Field(..., example="oanda")
    enabled: bool = True
    config_path: Optional[str] = Field(
        default=None,
        description="Optional reference to a YAML configuration file",
    )


class StrategyControlResponse(APIModel):
    """Response returned when controlling strategies."""

    message: str
    instance: StrategyInstanceSchema


class StrategyMetrics(APIModel):
    """Rollup metrics for a strategy instance."""

    realised_pnl: float = 0.0
    unrealised_pnl: float = 0.0
    avg_spread_bps: float | None = None
    fills: int | None = None
    last_signal: str | None = None


class StrategyInstanceSchema(APIModel):
    """Detailed representation of a strategy instance."""

    id: str
    name: StrategyType
    symbol: str
    venue: str
    enabled: bool
    status: StrategyStatus
    config_path: Optional[str]
    created_at: Optional[str]
    updated_at: Optional[str]
    started_at: Optional[str]
    stopped_at: Optional[str]
    last_heartbeat: Optional[str]
    metrics: StrategyMetrics | None = None
    error_message: Optional[str] = None


class StrategyListResponse(APIModel):
    """Page of strategy instances with aggregates."""

    items: list[StrategyInstanceSchema]
    total: int
    running: int


class StrategyEventPayload(APIModel):
    """Payload for a strategy event."""

    id: int
    created_at: str
    level: str
    message: str
    payload: dict | None = None


class ApprovalRequest(APIModel):
    """Payload for human-in-the-loop approval requests."""

    reference: str
    action: str
    approved: bool
    approver: str = Field(..., description="Identifier of the approver")


class ApprovalResponse(APIModel):
    """Response payload for approvals."""

    approved: bool
    reference: str


class ApprovalRecordSchema(APIModel):
    """Serialized approval record."""

    id: int
    reference: str
    action: str
    approved: bool
    approver: str
    created_at: str


class HealthResponse(APIModel):
    """Simple health response."""

    status: Literal["ok", "degraded", "error"]


class LiveConfigResponse(APIModel):
    """Response representing live configuration values."""

    strategy: StrategyConfig
    config: dict[str, object]
