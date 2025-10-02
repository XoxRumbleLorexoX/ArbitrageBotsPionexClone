"""UI router exposing a simple HTML dashboard."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from database.session import async_session
from services.strategies import StrategyService


router = APIRouter(tags=["ui"])
templates = Jinja2Templates(directory="ui/templates")

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = BASE_DIR / "configs"
SYMBOLS_PATH = CONFIG_DIR / "symbols.yaml"
STRATEGY_BLUEPRINTS_PATH = CONFIG_DIR / "strategies.yaml"


def _load_yaml(path: Path) -> dict[str, Any]:
    """Safely load a YAML document and return a dictionary."""
    if not path.exists():
        return {}
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = yaml.safe_load(handle)
            return data or {}
    except yaml.YAMLError:
        # Surface a blank structure if the YAML is malformed so the UI stays operational.
        return {}


def get_available_symbols() -> list[str]:
    """Return the configured trading symbols exposed in the UI dropdown."""
    payload = _load_yaml(SYMBOLS_PATH)
    symbols = payload.get("symbols", []) if isinstance(payload, dict) else []
    return [symbol for symbol in symbols if isinstance(symbol, str)]


def _summarise_blueprint(name: str, config_data: dict[str, Any]) -> dict[str, Any]:
    """Extract human-friendly summary fields from a blueprint config."""
    summary: dict[str, Any] = {"headline": None, "fields": []}
    if name == "grid":
        grid_config = config_data.get("grid") if isinstance(config_data, dict) else {}
        if isinstance(grid_config, dict):
            lower = grid_config.get("lower_bound")
            upper = grid_config.get("upper_bound")
            if lower is not None and upper is not None:
                summary["headline"] = f"Range {lower} – {upper}"
            fields = [
                ("Symbol", grid_config.get("symbol")),
                ("Step size", grid_config.get("step_size")),
                ("Capital/grid", grid_config.get("capital_per_grid")),
                ("Max orders", grid_config.get("max_orders")),
            ]
            summary["fields"] = [
                {"label": label, "value": value}
                for label, value in fields
                if value is not None
            ]
    elif name == "arbitrage":
        arb_config = config_data.get("arbitrage") if isinstance(config_data, dict) else {}
        if isinstance(arb_config, dict):
            venues = arb_config.get("venues")
            if isinstance(venues, list) and venues:
                summary["headline"] = f"Venues: {', '.join(str(v) for v in venues)}"
            fields = [
                ("Symbol", arb_config.get("symbol")),
                ("Notional", arb_config.get("notional")),
                ("Fees (bps)", arb_config.get("fee_bps")),
                ("Slippage (bps)", arb_config.get("slippage_bps")),
                (
                    "Triangles",
                    " → ".join(" / ".join(pair) for pair in arb_config.get("triangular_pairs", []) if isinstance(pair, list))
                    if arb_config.get("triangular_pairs")
                    else None,
                ),
            ]
            summary["fields"] = [
                {"label": label, "value": value}
                for label, value in fields
                if value
            ]
    return summary


def get_strategy_blueprints() -> list[dict[str, Any]]:
    """Return the documented strategy templates to display in the UI."""
    payload = _load_yaml(STRATEGY_BLUEPRINTS_PATH)
    entries = payload.get("strategies", []) if isinstance(payload, dict) else []
    result: list[dict[str, Any]] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        name = entry.get("name", "unknown")
        config_path = entry.get("config_path")
        config_data: dict[str, Any] = {}
        if isinstance(config_path, str):
            candidate = Path(config_path)
            if not candidate.is_absolute():
                candidate = (BASE_DIR / candidate).resolve()
            # Ensure resolution within repo to avoid path traversal issues.
            try:
                if candidate.is_file() and candidate.is_relative_to(BASE_DIR):  # type: ignore[attr-defined]
                    config_data = _load_yaml(candidate)
            except AttributeError:
                if candidate.is_file() and str(candidate).startswith(str(BASE_DIR)):
                    config_data = _load_yaml(candidate)
            except (OSError, RuntimeError):
                config_data = {}

        summary = _summarise_blueprint(name, config_data if isinstance(config_data, dict) else {})
        result.append(
            {
                "name": name,
                "symbol": entry.get("symbol", "-"),
                "venue": entry.get("venue", "-"),
                "config_path": config_path,
                "summary": summary,
                "config": config_data,
            }
        )
    return result


def _strategy_to_dict(instance: Any) -> dict[str, Any]:
    metrics = instance.metrics or {}
    return {
        "id": str(instance.id),
        "name": instance.name.value if hasattr(instance.name, "value") else instance.name,
        "symbol": instance.symbol,
        "venue": instance.venue,
        "enabled": instance.enabled,
        "status": instance.status.value if hasattr(instance.status, "value") else instance.status,
        "config_path": instance.config_path,
        "created_at": instance.created_at.isoformat() if instance.created_at else None,
        "started_at": instance.started_at.isoformat() if instance.started_at else None,
        "stopped_at": instance.stopped_at.isoformat() if instance.stopped_at else None,
        "last_heartbeat": instance.last_heartbeat.isoformat() if instance.last_heartbeat else None,
        "metrics": metrics,
        "error_message": instance.error_message,
    }


@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request) -> HTMLResponse:
    """Render the trading control center showing open strategies and tooling."""
    async with async_session() as session:
        service = StrategyService(session)
        strategies = await service.list_instances()
        counts = await service.aggregate_counts()

    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "strategies": [_strategy_to_dict(s) for s in strategies],
            "strategy_counts": counts,
            "available_symbols": get_available_symbols(),
            "strategy_blueprints": get_strategy_blueprints(),
        },
    )
