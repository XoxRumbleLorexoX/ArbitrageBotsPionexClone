"""Risk management utilities."""
from __future__ import annotations

from dataclasses import dataclass
from typing import NamedTuple

from risk.config import RiskConfig


class TradeCandidate(NamedTuple):
    symbol: str
    notional: float
    realised_pnl: float
    unrealised_pnl: float


@dataclass
class RiskManager:
    """Evaluate trading decisions against configured guardrails."""

    config: RiskConfig
    starting_equity: float
    turnover_today: float = 0.0
    peak_equity: float | None = None

    def __post_init__(self) -> None:
        self.peak_equity = self.starting_equity

    def check_trade(self, candidate: TradeCandidate) -> bool:
        """Return True if the trade is permitted under risk rules."""
        turnover_limit = self.starting_equity * (self.config.max_daily_turnover_pct / 100)
        projected_turnover = self.turnover_today + candidate.notional
        if projected_turnover > turnover_limit:
            return False
        per_trade_limit = self.starting_equity * (self.config.per_trade_risk_pct / 100)
        if candidate.notional > per_trade_limit:
            return False
        return True

    def update_equity(self, realised_pnl: float, unrealised_pnl: float) -> None:
        """Update drawdown measurements after a trade."""
        equity = self.starting_equity + realised_pnl + unrealised_pnl
        if self.peak_equity is None or equity > self.peak_equity:
            self.peak_equity = equity
        if self.peak_equity:
            drawdown_pct = (self.peak_equity - equity) / self.peak_equity * 100
            if drawdown_pct >= self.config.max_drawdown_pct:
                raise RuntimeError("Risk kill-switch triggered: drawdown limit reached")

    def register_turnover(self, notional: float) -> None:
        self.turnover_today += notional
