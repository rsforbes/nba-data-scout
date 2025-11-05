# Contributing to NBA Data Scout

Thank you for your interest in contributing to NBA Data Scout! This guide will help you understand our development workflow, testing requirements, and code quality standards.

## Table of Contents

- [Development Setup](#development-setup)
- [Development Workflow](#development-workflow)
- [Test-Driven Development](#test-driven-development)
- [Testing Requirements](#testing-requirements)
- [Test Coverage Goals](#test-coverage-goals)
- [Code Style Guidelines](#code-style-guidelines)
- [Commit Conventions](#commit-conventions)
- [Pull Request Process](#pull-request-process)

## Development Setup

This project uses Poetry for dependency management and runs in a dev container.

### Prerequisites

- Docker (for dev container)
- VS Code with Remote-Containers extension (recommended)

### Getting Started

1. Clone the repository
2. Open in VS Code and reopen in dev container when prompted
3. Dependencies will be installed automatically via `post-create-command.sh`

### Manual Setup

If not using the dev container:

```bash
# Install dependencies
poetry install

# Install Playwright browser dependencies (requires sudo)
sudo poetry run playwright install-deps
```

## Development Workflow

### Before Committing

Always run these commands before committing:

```bash
# Format code with black and isort
make format

# Run linting checks (flake8, pylint)
make lint

# Run unit tests with coverage
make test

# Or run all checks at once
make check
```

**Never commit code that doesn't pass `make check`.**

## Test-Driven Development

We follow strict Test-Driven Development (TDD) practices:

### The Red-Green-Refactor Cycle

1. **Red** - Write a failing test that defines desired behavior
2. **Green** - Write minimal code to make the test pass
3. **Refactor** - Improve code quality while keeping tests green

### TDD Workflow Example

```bash
# 1. Write failing test
poetry run pytest tests/unit/filtering/test_url_classifier.py -k test_classifies_api_domain
# Test fails (Red)

# 2. Implement feature to make test pass
# Edit src/nba_data_scout/filtering/url_classifier.py

# 3. Verify test passes
poetry run pytest tests/unit/filtering/test_url_classifier.py -k test_classifies_api_domain
# Test passes (Green)

# 4. Refactor and ensure tests still pass
make format && make lint
poetry run pytest tests/unit/filtering/test_url_classifier.py
# All tests still pass
```

### When to Write Tests

- **Always write tests FIRST** before implementation
- One test per behavior/feature
- Test both happy paths and error cases
- Test edge cases and boundary conditions

## Testing Requirements

### Test Organization

Tests are organized in two directories:

```
tests/
├── unit/              # Fast, isolated unit tests (no I/O, no browser)
│   ├── discovery/
│   ├── filtering/
│   ├── inspection/
│   └── storage/
└── integration/       # Slower integration tests (real browser, I/O)
```

### Unit Tests

**Purpose:** Test individual components in isolation

**Characteristics:**
- Fast (milliseconds per test)
- No external dependencies (no network, file I/O, databases)
- Use test doubles (FakeEventLog, mocks) instead of real dependencies
- Test public API only

**Example:**
```python
def test_classifies_api_domain():
    """Classifies URLs from known API domains."""
    log = FakeEventLog()
    classifier = URLClassifier(log)

    log.append("link.discovered", {
        "url": "https://stats.nba.com/stats/playergamelog",
        "source": "js_fetch",
        "discovered_from": "https://www.nba.com",
    })

    events = [e for e in log.events if e.event_type == "api.discovered"]
    assert len(events) == 1
```

### Integration Tests

**Purpose:** Test components working together with real dependencies

**Characteristics:**
- Slower (seconds per test)
- Use real browser (Playwright), file I/O, etc.
- Test end-to-end workflows
- Fewer tests, higher value

**Example:**
```python
async def test_crawl_publishes_events():
    """PlaywrightEngine publishes events when crawling."""
    log = InMemoryEventLog()
    engine = PlaywrightEngine(log)

    await engine.start()
    await engine.discover("https://example.com")
    await engine.stop()

    events = list(log.replay(["dom.loaded"]))
    assert len(events) == 1
```

### Running Tests

```bash
# Run all unit tests with coverage
make test

# Run integration tests
poetry run pytest tests/integration -v

# Run specific test file
poetry run pytest tests/unit/filtering/test_url_classifier.py -v

# Run specific test
poetry run pytest tests/unit/filtering/test_url_classifier.py -k test_classifies_api_domain
```

## Test Coverage Goals

### Industry Standards

- **60-70%** - Acceptable for most projects
- **70-80%** - Good coverage, industry standard
- **80-90%** - Very good, high-quality projects
- **90%+** - Excellent, mission-critical systems

### Our Target: **80%+**

**Current coverage: 86%** ✓

We aim for 80%+ coverage on unit tests. This is considered **very good** by industry standards.

### Why Not 100%?

- **Architecture matters** - Components tested via integration tests (like PlaywrightEngine) pull unit test coverage down
- **Diminishing returns** - Going from 90% to 100% often requires testing unreachable error conditions
- **Quality over quantity** - Focus on meaningful tests over hitting arbitrary numbers

### What to Test

**High priority:**
- Public API methods
- Business logic and algorithms
- Error handling for common cases
- Data transformations

**Lower priority:**
- Private methods (test via public API)
- Trivial getters/setters
- Framework code (Playwright, asyncio internals)
- Unreachable error conditions

### Coverage Report

View detailed coverage report:

```bash
poetry run pytest tests/unit --cov=src --cov-report=html
open htmlcov/index.html
```

## Code Style Guidelines

### General Principles

1. **Clarity over cleverness** - Write code that's easy to understand
2. **Composition over inheritance** - Prefer small, composable functions
3. **Avoid private methods** - Prefer small, testable public methods
4. **Immutability** - Prefer immutable data structures (frozen dataclasses)

### Docstrings

Write docstrings for:
- **Public APIs** - Classes, functions, methods users will call
- **Complex logic** - Algorithms that need explanation
- **Non-obvious behavior** - Surprising or counter-intuitive code

Skip docstrings for:
- **Self-explanatory code** - Clear names and type hints
- **Simple properties/getters** - Obvious functionality
- **Test functions** - Test name explains it
- **Dataclasses** - Obvious fields with type hints

**Format:** Use Google-style docstrings

```python
def classify_url(url: str) -> Optional[str]:
    """Classify URL into a category.

    Args:
        url: URL to classify

    Returns:
        Category name (api, cdn) or None
    """
```

### Test File Organization

For test files with multiple test classes, include a module docstring:

```python
"""Unit tests for URLClassifier.

Tests are organized by feature:
- TestURLClassifierInterface: Basic interface and setup
- TestURLClassifierAPIClassification: API URL classification
- TestURLClassifierEventPublishing: Event publishing behavior
"""
```

### Formatting

- **Line length:** 88 characters (Black default)
- **Imports:** Sorted by isort (stdlib, third-party, local)
- **Strings:** Double quotes (Black default)
- **No emojis** - Avoid emojis in code, comments, or documentation

### Type Hints

Use type hints for all function signatures:

```python
from typing import Optional

def classify_url(self, url: str) -> Optional[str]:
    """Classify URL into a category."""
    ...
```

### Linting Standards

Code must pass:
- **flake8** - PEP 8 compliance, code quality
- **pylint** - Code analysis, target 10/10 score
- **black** - Code formatting (auto-applied)
- **isort** - Import sorting (auto-applied)

## Commit Conventions

We follow Conventional Commits format. See [COMMITS.md](COMMITS.md) for detailed guidelines.

### Commit Message Format

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Common Types

- `feat:` - New feature
- `fix:` - Bug fix
- `refactor:` - Code refactoring
- `test:` - Adding/updating tests
- `docs:` - Documentation changes
- `chore:` - Dependency updates, tooling

### Example

```
feat(filtering): add URLClassifier with regex-based configuration

Implements Layer 4 URL classification with external YAML config.
Classification rules use regex patterns for precise matching.

- Add URLClassifier with regex pattern support
- Create config/url_classification.yaml
- Add 18 unit tests with 95% coverage
- Update CLAUDE.md and EXAMPLES.md

Closes #42
```

## Pull Request Process

### Before Submitting PR

1. **Write tests first** (TDD)
2. **Implement feature** to pass tests
3. **Run `make check`** - All checks must pass
4. **Update documentation** - CLAUDE.md, EXAMPLES.md, docstrings
5. **Write clear commit messages** - Follow commit conventions

### PR Checklist

- [ ] All tests pass (`make check`)
- [ ] Code coverage maintained or improved
- [ ] Documentation updated (if applicable)
- [ ] Examples updated (if applicable)
- [ ] Commit messages follow conventions
- [ ] No unrelated changes included

### Review Process

1. **Submit PR** with clear description
2. **Address feedback** from reviewers
3. **Keep commits clean** - One logical change per commit
4. **Squash if needed** - Multiple commits for same feature

## Questions?

If you have questions about contributing:
- Check existing documentation (CLAUDE.md, ARCHITECTURE.md, COMMITS.md)
- Open an issue for clarification
- Reach out to maintainers

Thank you for contributing to NBA Data Scout!
