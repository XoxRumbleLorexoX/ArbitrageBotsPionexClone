"""ORM models backing the strategy lifecycle."""
from __future__ import annotations

import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Enum, ForeignKey, String, Text, event
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .session import Base


class StrategyStatus(str, enum.Enum):
    """Lifecycle states for a strategy instance."""

    PENDING = "pending"
    RUNNING = "running"
    STOPPED = "stopped"
    FAILED = "failed"
    COMPLETED = "completed"


class StrategyType(str, enum.Enum):
    """Supported strategy types."""

    GRID = "grid"
    ARBITRAGE = "arbitrage"


class StrategyInstance(Base):
    """Represents a single execution of a strategy."""

    __tablename__ = "strategy_instances"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[StrategyType] = mapped_column(
        Enum(StrategyType, name="strategy_type"), nullable=False
    )
    symbol: Mapped[str] = mapped_column(String(64), nullable=False)
    venue: Mapped[str] = mapped_column(String(64), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    config_path: Mapped[str | None] = mapped_column(String(256))
    status: Mapped[StrategyStatus] = mapped_column(
        Enum(StrategyStatus, name="strategy_status"),
        default=StrategyStatus.PENDING,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    stopped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_heartbeat: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    metrics: Mapped[dict | None] = mapped_column(JSONB)
    error_message: Mapped[str | None] = mapped_column(Text)

    events: Mapped[list["StrategyEvent"]] = relationship(
        back_populates="strategy", cascade="all, delete-orphan", lazy="selectin"
    )


class StrategyEvent(Base):
    """Discrete events associated with a strategy run."""

    __tablename__ = "strategy_events"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    strategy_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("strategy_instances.id", ondelete="CASCADE")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    level: Mapped[str] = mapped_column(String(16), default="info")
    message: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict | None] = mapped_column(JSONB)

    strategy: Mapped[StrategyInstance] = relationship(back_populates="events")


class ApprovalRecord(Base):
    """Stores approvals captured via the API."""

    __tablename__ = "approvals"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    reference: Mapped[str] = mapped_column(String(128), nullable=False)
    action: Mapped[str] = mapped_column(String(256), nullable=False)
    approved: Mapped[bool] = mapped_column(Boolean, nullable=False)
    approver: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


@event.listens_for(StrategyInstance, "before_insert", propagate=True)
def _set_created(mapper, connection, target: StrategyInstance) -> None:  # noqa: D401
    """Ensure timestamps are populated when a strategy instance is created."""

    now = datetime.now(timezone.utc)
    if target.created_at is None:
        target.created_at = now
    target.updated_at = now


@event.listens_for(StrategyInstance, "before_update", propagate=True)
def _set_updated(mapper, connection, target: StrategyInstance) -> None:  # noqa: D401
    """Touch the updated timestamp on every mutation."""

    target.updated_at = datetime.now(timezone.utc)
