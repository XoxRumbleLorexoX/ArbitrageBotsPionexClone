"""Configuration objects for the grid trading engine."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class GridConfig:
    """Defines how the grid strategy should be parameterised."""

    symbol: str
    lower_bound: float
    upper_bound: float
    step_size: float
    capital_per_grid: float
    base_currency: str
    quote_currency: str
    max_orders: int

    def validate(self) -> None:
        """Validate that configuration values are internally consistent."""
        if self.lower_bound >= self.upper_bound:
            raise ValueError("lower_bound must be less than upper_bound")
        if self.step_size <= 0:
            raise ValueError("step_size must be positive")
        if self.capital_per_grid <= 0:
            raise ValueError("capital_per_grid must be positive")
        if self.max_orders <= 0:
            raise ValueError("max_orders must be positive")
        span = self.upper_bound - self.lower_bound
        if self.step_size >= span:
            raise ValueError("step_size must be smaller than the price span")
