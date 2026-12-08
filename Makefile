.PHONY: install run test lint format

install:
	uv sync

run:
	uv run uvicorn character_graph.main:app --reload

test:
	uv run pytest

lint:
	uv run ruff check .

format:
	uv run ruff format .
