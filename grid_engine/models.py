"""Shared data models used by the grid engine."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


GridSide = Literal["buy", "sell"]


@dataclass(slots=True)
class GridOrder:
    """Represents a single grid order level."""

    price: float
    size: float
    side: GridSide


@dataclass(slots=True)
class GridState:
    """Tracks current grid orders and realised/unrealised PnL."""

    orders: list[GridOrder]
    realised_pnl: float = 0.0
    unrealised_pnl: float = 0.0
