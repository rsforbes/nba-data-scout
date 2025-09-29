# Conventional Commits Reference

This document defines the commit types used in our codebase following the [Conventional Commits specification](https://www.conventionalcommits.org/). Each commit message must start with one of these predefined types to ensure consistency and enable automated tooling.

## TL;DR

### Core Types:

- `feat` - A new feature for the user (triggers versioning)
- `fix` - A bug fix for the user (triggers versioning)
- `docs` - Documentation only changes
- `style` - Changes that don't affect code meaning (whitespace, formatting, semicolons)
- `refactor` - Code changes that neither fix bugs nor add features
- `test` - Adding missing tests or correcting existing tests

### Build & Infrastructure:

- `build` - Changes affecting the build system or external dependencies
- `ci` - Changes to CI configuration files and scripts
- `chore` - Other changes that don't modify src or test files (updating grunt tasks, etc.)
- `perf` - Code changes that improve performance
- `revert` - Reverts a previous commit

### Commit Message Format

```
<type>[optional scope]: <description>

[optional body]

[optional footer(s)]
```

---

## Commit Types

### Core Product Changes

#### `feat`

**Purpose:** New features or functionality for end users

**Triggers:** Minor version bump in semantic versioning

**Examples:**
```
feat: add user authentication system
feat(api): implement pagination for search results
feat: support dark mode theme
```

#### `fix`

**Purpose:** Bug fixes that resolve issues for end users

**Triggers:** Patch version bump in semantic versioning

**Examples:**
```
fix: resolve login timeout issue
fix(parser): handle malformed JSON gracefully
fix: correct calculation in tax module
```

### Code Quality & Structure

#### `refactor`

**Purpose:** Code changes that improve structure without changing external behavior

**Impact:** No functional changes for end users

**Examples:**
```
refactor: extract validation logic into separate module
refactor(auth): simplify token handling logic
refactor: migrate from class components to hooks
```

#### `perf`

**Purpose:** Changes that improve performance

**Impact:** Better performance for end users

**Examples:**
```
perf: optimize database queries for user dashboard
perf(images): implement lazy loading for gallery
perf: reduce bundle size by 30%
```

#### `style`

**Purpose:** Formatting, whitespace, code style changes

**Impact:** No functional changes

**Examples:**
```
style: fix indentation in component files
style: add missing semicolons
style(css): organize property declarations alphabetically
```

### Testing & Quality Assurance

#### `test`

**Purpose:** Adding, updating, or fixing tests

**Impact:** Improves code reliability and coverage

**Examples:**
```
test: add unit tests for authentication module
test(api): increase coverage for error handling
test: fix flaky integration test
```

### Documentation

#### `docs`

**Purpose:** Documentation changes only

**Impact:** Better developer and user understanding

**Examples:**
```
docs: update API documentation for v2.0
docs: add contributing guidelines
docs(readme): fix installation instructions
```

### Build & Infrastructure

#### `build`

**Purpose:** Changes to build system, dependencies, or external tools

**Impact:** Affects how the project is built or deployed

**Examples:**
```
build: upgrade webpack to version 5
build(deps): update react to 18.2.0
build: configure Docker for production deployment
```

#### `ci`

**Purpose:** Changes to continuous integration configuration

**Impact:** Affects automated testing and deployment pipelines

**Examples:**
```
ci: add automated security scanning
ci(github): update Node.js version in workflows
ci: configure deployment to staging environment
```

### Maintenance & Miscellaneous

#### `chore`

**Purpose:** Maintenance tasks, tooling, and changes that don't affect the product

**Impact:** Improves developer experience but not end-user functionality

**Examples:**
```
chore: add devcontainer support
chore(deps): update development dependencies
chore: configure IDE settings for team consistency
```

#### `revert`

**Purpose:** Reverts a previous commit

**Format:** Should reference the commit being reverted

**Examples:**
```
revert: revert "feat: add experimental payment gateway"
revert(api): revert changes to authentication endpoint
```

---

## Decision Guidelines

### Product vs Development Impact

- **Product Impact** (`feat`, `fix`, `perf`): Changes that affect end users or product functionality
- **Development Impact** (`chore`, `ci`, `build`): Changes that affect development process but not the product

### When in Doubt

Ask these questions:

- Does this change product functionality? → `feat` or `fix`
- Does this improve performance for users? → `perf`
- Does this change how code works internally? → `refactor`
- Does this affect the build or deployment process? → `build` or `ci`
- Is this a development tool or process improvement? → `chore`

---

## Breaking Changes

Any commit type can include breaking changes by:

- Adding `!` after the type: `feat!: remove deprecated API endpoints`
- Adding `BREAKING CHANGE:` in the footer

---

## Scope Usage

Scopes are optional but recommended for larger projects:

```
feat(auth): add two-factor authentication
fix(payment): resolve credit card validation
docs(api): update endpoint documentation
```

---

## Tools Integration

These commit types integrate with:

- **Semantic versioning**: `feat` triggers minor, `fix` triggers patch, `BREAKING CHANGE` triggers major
- **Changelog generation**: Automatically categorizes changes in release notes
- **CI/CD pipelines**: Can trigger different deployment strategies based on commit type

---

## Enforcement

All projects should implement commit linting to enforce these conventions. Commits that don't follow this format should be rejected during the pre-commit hook or CI pipeline.