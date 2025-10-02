# Contributing to NBA Data Scout

Thank you for your interest in contributing to NBA Data Scout! This document provides guidelines for contributing to the project.

## Getting Started

### Development Environment

This project uses a dev container for a consistent development environment. To get started:

1. Open the project in VS Code
2. Install the "Dev Containers" extension
3. Click "Reopen in Container" when prompted
4. The container will automatically set up Python 3.13, Poetry, and all dependencies

### Project Setup

Once in the dev container, the environment is ready to use:

```bash
# The Poetry virtual environment is automatically activated
# Run tests
poetry run pytest

# Format code
poetry run black .

# Run linter
poetry run pylint src/
```

## Commit Guidelines

This project follows [Conventional Commits](https://www.conventionalcommits.org/) for commit messages. This enables automated versioning and changelog generation.

**Quick Reference:**
```
<type>[optional scope]: <description>

[optional body]

[optional footer(s)]
```

**Common commit types:**
- `feat:` - New features
- `fix:` - Bug fixes
- `docs:` - Documentation changes
- `test:` - Test additions or updates
- `refactor:` - Code refactoring
- `chore:` - Maintenance tasks

For detailed information about commit types and guidelines, see [docs/COMMITS.md](docs/COMMITS.md).

## Code Style

- **Formatter:** Black (automatically run on save)
- **Linter:** Pylint + Flake8
- **Import sorting:** isort
- **Python version:** 3.13+
- **Public APIs:** All methods should be public (testable) unless truly internal
- **Type hints:** Required for all function signatures
- **Docstrings:** Required for public APIs

## Pull Request Process

1. Create a feature branch from `main`
2. Make your changes following the code style guidelines
3. Ensure all tests pass
4. Follow conventional commit format for all commits
5. Open a pull request with a clear description of changes

## Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the complete technical architecture, design patterns, and event-driven architecture details.

## Questions?

If you have questions or need help, please open an issue on GitHub.