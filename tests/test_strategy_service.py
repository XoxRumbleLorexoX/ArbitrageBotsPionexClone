import asyncio

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from api.schemas import StrategyConfig
from database.models import StrategyStatus, StrategyType
from database.session import Base
from services.strategies import StrategyService


@pytest.fixture()
async def session() -> AsyncSession:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async_session = async_sessionmaker(engine, expire_on_commit=False)
    async with async_session() as session:
        yield session
    await engine.dispose()


@pytest.mark.asyncio
async def test_start_strategy_creates_record_and_prevents_duplicates(session: AsyncSession) -> None:
    service = StrategyService(session)
    config = StrategyConfig(
        name=StrategyType.GRID,
        symbol="EUR_USD",
        venue="oanda",
        enabled=True,
        config_path=None,
    )

    instance, created = await service.start_strategy(config)
    await session.commit()

    assert created is True
    assert instance.id is not None

    duplicate, created_again = await service.start_strategy(config)
    await session.commit()

    assert created_again is False
    assert duplicate.id == instance.id

    counts = await service.aggregate_counts()
    assert counts["total"] == 1
    assert counts["running"] == 0


@pytest.mark.asyncio
async def test_stop_strategy_updates_status_and_records_event(session: AsyncSession) -> None:
    service = StrategyService(session)
    config = StrategyConfig(
        name=StrategyType.ARBITRAGE,
        symbol="GBP_USD",
        venue="multi",
        enabled=True,
        config_path=None,
    )

    instance, _ = await service.start_strategy(config)
    await session.commit()

    await service.mark_running(str(instance.id), metrics={"realised_pnl": 1.25})
    await session.commit()

    counts = await service.aggregate_counts()
    assert counts["running"] == 1

    stopped = await service.stop_strategy(config)
    await session.commit()

    assert stopped is not None
    assert stopped.status == StrategyStatus.STOPPED
    assert stopped.stopped_at is not None

    events = await service.list_events(str(instance.id), limit=10)
    assert len(events) >= 2
    assert any("stop" in event.message.lower() for event in events)

    counts = await service.aggregate_counts()
    assert counts["running"] == 0
*** End Patch
