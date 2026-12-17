.PHONY: up down install dev-api test lint build-web eval-local
COMPOSE = docker compose -f deploy/docker/docker-compose.yml

up:
	$(COMPOSE) up -d --build

down:
	$(COMPOSE) down

install:
	python -m pip install -e './packages/core[dev,anthropic]' -e './apps/api[dev]' -e './apps/worker[dev]'

dev-api:
	cd apps/api && python -m uvicorn app.main:app --reload --port 8000

test:
	cd packages/core && python -m pytest -q
	cd apps/api && python -m pytest -q
	cd apps/worker && python -m pytest -q

lint:
	python -m ruff check apps/api/app

build-web:
	cd apps/web && npm ci && npm run build

eval-local:
	python eval/runners/run_retrieval_eval.py --local
