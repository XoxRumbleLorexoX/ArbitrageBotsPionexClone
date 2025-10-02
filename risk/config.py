"""Risk configuration dataclasses."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class RiskConfig:
    """Represents numeric guardrails for strategy risk controls."""

    max_daily_turnover_pct: float
    per_trade_risk_pct: float
    max_drawdown_pct: float
