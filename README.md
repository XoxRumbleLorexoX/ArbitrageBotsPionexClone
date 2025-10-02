# UK Grid & Arbitrage Bot

Production-ready scaffold for a UK-friendly Pionex-style grid and arbitrage bot focused on FX trading with OANDA as the primary venue. Optional connectors for Kraken and Coinbase are included as extendable stubs. The project ships with FastAPI, PostgreSQL, Redis, Docker Compose orchestration, linting, type checking, and minimal unit tests.

## Features

- 🧱 **Grid engine**: configurable bounds, automatic order regeneration, realised/unrealised PnL tracking.
- 🔁 **Arbitrage engine**: multi-venue price aggregation, fee-aware spread analysis, atomic execution coordinator.
- 🤝 **Broker layer**: OANDA connector plus Kraken & Coinbase stubs following a shared interface.
- 🛡️ **Risk controls**: turnover and per-trade guardrails, kill-switch for drawdowns, no leverage assumptions.
- 📒 **Ledger**: append-only, hashed entries with CSV export aligned with HMRC CGT needs.
- 🌐 **FastAPI**: endpoints for strategy control, approvals, live config, webhooks placeholder, and health checks.
- 🎛️ **Pionex-style cockpit**: polished dashboard with presets, analytics, live event feed, and strategy controls.
- 🗄️ **Persistent state**: async PostgreSQL registry for strategies, approvals, and lifecycle events.
- ⚡ **Background orchestrator**: simulated runner that maintains heartbeats, metrics, and graceful completions.
- 🔐 **API security**: opt-in API key protection with rate limiting and audit-ready approval trail.
- ⚙️ **Configs & scripts**: YAML-driven strategy/risk settings, DB seeding, OHLCV backfill helpers.
- 📊 **Observability**: JSON logs, Prometheus counters/gauges, and heartbeat histograms for orchestration loops.

## Getting Started

### Prerequisites

- Python 3.11
- Docker & Docker Compose
- Make

### Environment Variables

Copy `.env.example` and populate secrets:

```bash
cp .env.example .env
```

Key values:

- `OANDA_API_KEY` / `OANDA_ACCOUNT_ID`: paper trading credentials recommended.
- `DATABASE_URL`: defaults to the Docker network Postgres DSN.
- `API_KEY`: optional shared secret enabling authenticated writes to the control API.
- Risk guardrails (`MAX_DAILY_TURNOVER_PCT`, etc.)

### Security & Rate Limiting

- Set `API_KEY` in `.env` to require the `X-API-Key` header for any mutating endpoints (`/api/strategies/*`, `/api/approvals`).
- The API is rate limited by default (`60` requests/minute per IP or API key) via `slowapi`. Adjust in `app/main.py` if you need a different policy.

### Local Development

Create a virtual environment and install dependencies:

```bash
make setup
```

Run the test suite:

```bash
make test
```

Type checking and linting:

```bash
make lint
```

### Containerised Stack

Start the API, PostgreSQL, and Redis services:

```bash
make up
```

The API will listen on `http://localhost:8000` with docs at `/docs`. Prometheus metrics are exposed at `/metrics` and the lightweight dashboard is served at `/`.

Stop or tear down containers:

```bash
make stop
make down
```

### Paper Trade Demo (OANDA Practice)

1. Ensure `.env` is filled with OANDA practice credentials.
2. Launch the stack with `make up`.
3. Use the `/api/strategies/start` endpoint (via Swagger UI) to start the grid or arbitrage strategy:

```json
{
  "name": "grid",
  "symbol": "EUR_USD",
  "venue": "oanda",
  "enabled": true,
  "config_path": "configs/grid_example.yaml"
}
```

4. Monitor the dashboard at `http://localhost:8000/` and Prometheus metrics at `/metrics`.
5. To stop, call `/api/strategies/stop` with the same payload.

### Database Utilities

- Seed reference tables: `python scripts/seed_db.py`
- Backfill local OHLCV data: `python scripts/backfill_ohlcv.py data/EUR_USD.csv EUR_USD`

### Testing Philosophy

The scaffold ships with starter unit tests for grid order placement and arbitrage spread calculations. Extend the suite with integration tests covering broker interactions, risk controls, and ledger exports as real execution logic is implemented.

## Repository Structure

```
uk-grid-arb-bot/
├── api/                # FastAPI routes & schemas
├── app/                # Application factory and startup hooks
├── arbitrage_engine/   # Aggregation, spread maths, execution coordinator
├── brokers/            # Venue connectors
├── configs/            # YAML configuration examples
├── grid_engine/        # Grid strategy configuration and engine
├── ledger/             # Append-only ledger implementations
├── observability/      # Logging and metrics utilities
├── risk/               # Risk config and manager
├── scripts/            # Operational scripts (DB seed, OHLCV backfill)
├── tests/              # Pytest unit tests
├── ui/                 # Minimal HTML dashboard
├── docker-compose.yml
├── Dockerfile
├── Makefile
├── pyproject.toml
└── README.md
```

## Next Steps

- Flesh out broker connectors with authenticated REST/WebSocket clients.
- Implement persistence and scheduling for the grid and arbitrage engines.
- Add Alembic migrations and richer database models for orders, fills, and ledger entries.
- Extend observability with distributed tracing and alerting hooks.

## Safety & Compliance

The project defaults to paper-trading mode. Always adhere to FCA regulations when deploying to production. Implement comprehensive audit logging and approval workflows before enabling live execution.
