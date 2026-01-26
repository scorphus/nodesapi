.PHONY: install dev test lint typecheck check fmt migrate up down

install:
	uv sync

dev:
	uv sync --all-extras

test:
	uv run pytest -v

lint:
	uv run ruff format --check nodesapi tests alembic
	uv run ruff check nodesapi tests alembic

typecheck:
	uv run ty check nodesapi tests

check: lint typecheck test

fmt:
	uv run ruff format nodesapi tests alembic
	uv run ruff check --fix nodesapi tests alembic

migrate:
	uv run alembic upgrade head

up:
	docker compose up -d

down:
	docker compose down
