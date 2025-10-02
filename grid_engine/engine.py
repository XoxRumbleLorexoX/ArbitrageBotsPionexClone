"""Grid trading engine implementation."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from grid_engine.config import GridConfig
from grid_engine.models import GridOrder, GridSide, GridState


@dataclass
class GridEngine:
    """Manages the lifecycle of grid orders for a given symbol."""

    config: GridConfig
    state: GridState = field(init=False)

    def __post_init__(self) -> None:
        self.config.validate()
        self.state = GridState(orders=[])

    def generate_grid_levels(self) -> list[float]:
        """Generate price levels between bounds using the configured step size."""
        levels = []
        price = self.config.lower_bound
        while price <= self.config.upper_bound and len(levels) < self.config.max_orders:
            levels.append(round(price, 5))
            price += self.config.step_size
        if not levels or levels[-1] != round(self.config.upper_bound, 5):
            if len(levels) < self.config.max_orders:
                levels.append(round(self.config.upper_bound, 5))
        return levels

    def _order_side(self, level: float) -> GridSide:
        mid = (self.config.lower_bound + self.config.upper_bound) / 2
        return "buy" if level <= mid else "sell"

    def _size_for_level(self, level: float) -> float:
        return round(self.config.capital_per_grid / max(level, 1e-8), 6)

    def bootstrap_orders(self) -> list[GridOrder]:
        """Initialise the order book for the strategy."""
        self.state.orders = [
            GridOrder(price=level, size=self._size_for_level(level), side=self._order_side(level))
            for level in self.generate_grid_levels()
        ]
        return self.state.orders

    def refresh_orders(self, current_price: float) -> list[GridOrder]:
        """Regenerate orders if price exits the configured band."""
        if current_price < self.config.lower_bound or current_price > self.config.upper_bound:
            shifted = self._shift_band(current_price)
            self.config = shifted
            return self.bootstrap_orders()
        return self.state.orders

    def record_fill(self, filled_price: float, size: float, side: GridSide) -> None:
        """Update realised PnL based on a fill event."""
        multiplier = 1 if side == "sell" else -1
        self.state.realised_pnl += multiplier * size * filled_price

    def mark_to_market(self, current_price: float) -> None:
        """Update unrealised PnL snapshot."""
        unrealised = 0.0
        for order in self.state.orders:
            direction = 1 if order.side == "buy" else -1
            unrealised += direction * order.size * (current_price - order.price)
        self.state.unrealised_pnl = unrealised

    def _shift_band(self, price: float) -> GridConfig:
        span = self.config.upper_bound - self.config.lower_bound
        half_span = span / 2
        new_lower = max(price - half_span, 0)
        new_upper = new_lower + span
        return GridConfig(
            symbol=self.config.symbol,
            lower_bound=new_lower,
            upper_bound=new_upper,
            step_size=self.config.step_size,
            capital_per_grid=self.config.capital_per_grid,
            base_currency=self.config.base_currency,
            quote_currency=self.config.quote_currency,
            max_orders=self.config.max_orders,
        )

    def pending_orders(self) -> Iterable[GridOrder]:
        """Return current pending orders."""
        return list(self.state.orders)
