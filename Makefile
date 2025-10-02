PYTHON ?= python3.11
PIP ?= $(PYTHON) -m pip
VENV ?= .venv

.DEFAULT_GOAL := help

help:
	@echo "Available targets:"
	@sed -n 's/^\([^:]*\):.*##\s\{1,\}\(.*\)/  make \1 \2/p' $(MAKEFILE_LIST)

setup: ## Create virtualenv and install dependencies
	$(PYTHON) -m venv $(VENV)
	$(VENV)/bin/python -m pip install --upgrade pip
	$(VENV)/bin/pip install -e .[dev]

format: ## Run black and ruff formatters
	$(VENV)/bin/black .
	$(VENV)/bin/ruff check --fix

lint: ## Run ruff and mypy
	$(VENV)/bin/ruff check .
	$(VENV)/bin/mypy .

migrate: ## Run alembic migrations (placeholder)
	@echo "Implement migrations in future"

up: ## Launch services via docker-compose
	docker compose up --build

up-detached: ## Launch services in detached mode
	docker compose up --build -d

stop: ## Stop services
	docker compose stop

down: ## Tear down docker-compose stack
	docker compose down -v

test: ## Run pytest suite
	$(VENV)/bin/pytest

cov: ## Run tests with coverage report
	$(VENV)/bin/pytest --cov=.

hooks: ## Install pre-commit hooks placeholder
	@echo "Add pre-commit hook configuration"
