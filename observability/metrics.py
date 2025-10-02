"""Prometheus metrics integration."""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter, Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

metrics_router = APIRouter()

REGISTRY = CollectorRegistry()

if multiproc_dir := os.getenv("PROMETHEUS_MULTIPROC_DIR"):
    Path(multiproc_dir).mkdir(parents=True, exist_ok=True)

STRATEGY_STARTS = Counter(
    "strategy_starts_total",
    "Number of times strategies have been started",
    registry=REGISTRY,
)

ACTIVE_STRATEGIES = Gauge(
    "strategy_running_gauge",
    "Number of strategies currently reported as running",
    registry=REGISTRY,
)
ACTIVE_STRATEGIES.set(0)

HEARTBEAT_LATENCY = Histogram(
    "strategy_heartbeat_seconds",
    "Synthetic heartbeat delays observed by the orchestrator",
    registry=REGISTRY,
    buckets=(0.5, 1, 2, 5, 10, 20, 30),
)


@metrics_router.get("/metrics")
async def scrape_metrics() -> Response:
    """Expose Prometheus formatted metrics."""
    payload = generate_latest(REGISTRY)
    return Response(payload, media_type=CONTENT_TYPE_LATEST)
