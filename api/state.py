"""Strategy service dependency wiring."""
from __future__ import annotations

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from database.session import get_session
from services.strategies import StrategyService


async def get_strategy_service(
    session: AsyncSession = Depends(get_session),
) -> StrategyService:
    """Provide a StrategyService instance for request handling."""

    return StrategyService(session)
