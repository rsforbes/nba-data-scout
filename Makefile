.PHONY: format lint test test-unit test-integration check all install clean

# Install dependencies
install:
	poetry install --sync

# Format code with black and isort
format:
	poetry run black src/ tests/ examples/
	poetry run isort src/ tests/ examples/

# Run linters
lint:
	poetry run flake8 src/ tests/ examples/
	poetry run pylint src/ tests/ examples/

# Run all tests with coverage
test:
	poetry run pytest --cov=src --cov-report=term-missing

# Run only unit tests
test-unit:
	poetry run pytest tests/unit --cov=src --cov-report=term-missing

# Run only integration tests
test-integration:
	poetry run pytest tests/integration --cov=src --cov-report=term-missing

# Run all checks with only unit tests (fast, use before committing)
check: format lint test-unit

# Run all checks including integration tests (slower, use before major commits)
check-full: format lint test

# Run all checks without formatting (for CI)
ci: lint test

# Clean up cache and build artifacts
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	rm -rf .coverage htmlcov/ dist/ build/

# Default target
all: check
