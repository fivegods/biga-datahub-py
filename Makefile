.PHONY: install test lint format sync clean help

# Default target
help:
	@echo "Available targets:"
	@echo "  install     - Install dependencies using Poetry"
	@echo "  test        - Run all tests"
	@echo "  test-cov    - Run tests with coverage report"
	@echo "  lint        - Run pylint on source code"
	@echo "  format      - Format code with black and isort"
	@echo "  check       - Check code formatting without changes"
	@echo "  sync        - Sync all daily bar data"
	@echo "  clean       - Remove cache and temporary files"
	@echo "  redis-test  - Test Redis connection"

# Install dependencies
install:
	poetry install

# Run all tests
test:
	poetry run pytest -v

# Run tests with coverage
test-cov:
	poetry run pytest --cov=src --cov-report=term-missing

# Run pylint
lint:
	poetry run pylint src

# Format code
format:
	poetry run black src tests
	poetry run isort src tests

# Check formatting without changes
check:
	poetry run black --check src tests
	poetry run isort --check-only src tests

# Sync all daily bar data
sync:
	poetry run python -m src.datahub.main

# Test Redis connection
redis-test:
	poetry run pytest tests/test_cache.py::TestRedisConnection -v

# Clean cache and temporary files
clean:
	rm -rf .pytest_cache
	rm -rf __pycache__
	rm -rf src/**/__pycache__
	rm -rf tests/__pycache__
	rm -rf .coverage
	rm -rf htmlcov
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
