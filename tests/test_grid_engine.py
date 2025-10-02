from grid_engine.config import GridConfig
from grid_engine.engine import GridEngine


def test_bootstrap_orders_creates_levels_with_expected_sides() -> None:
    config = GridConfig(
        symbol="EUR_USD",
        lower_bound=1.19,
        upper_bound=1.21,
        step_size=0.005,
        capital_per_grid=1000,
        base_currency="EUR",
        quote_currency="USD",
        max_orders=10,
    )
    engine = GridEngine(config)

    orders = engine.bootstrap_orders()

    assert len(orders) >= 4
    mid = (config.lower_bound + config.upper_bound) / 2
    for order in orders:
        if order.price <= mid:
            assert order.side == "buy"
        else:
            assert order.side == "sell"
        assert order.size > 0


def test_refresh_orders_rebuilds_when_price_breaks_band() -> None:
    config = GridConfig(
        symbol="EUR_USD",
        lower_bound=1.0,
        upper_bound=1.1,
        step_size=0.01,
        capital_per_grid=1000,
        base_currency="EUR",
        quote_currency="USD",
        max_orders=20,
    )
    engine = GridEngine(config)
    original = engine.bootstrap_orders()

    refreshed = engine.refresh_orders(current_price=1.2)

    assert refreshed != original
    assert all(config.lower_bound <= order.price <= config.upper_bound for order in refreshed)
