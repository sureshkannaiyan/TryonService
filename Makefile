.PHONY: install dev test lint
install:
	python -m pip install -e '.[dev]'
dev:
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
test:
	pytest -q
lint:
	ruff check .
