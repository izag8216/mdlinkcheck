# Contributing to mdlinkcheck

Thank you for your interest in contributing.

## Development Setup

```bash
git clone https://github.com/izag8216/mdlinkcheck.git
cd mdlinkcheck
pip install -e ".[dev]"
```

## Running Tests

```bash
pytest
pytest --cov=mdlinkcheck --cov-report=term-missing
```

## Code Style

- Python 3.10+ with type hints
- Follow existing patterns in the codebase
- No external dependencies in core (stdlib only)
- Tests required for new features

## Pull Requests

1. Fork the repo
2. Create a feature branch
3. Add tests for your changes
4. Ensure all tests pass
5. Submit a PR with a clear description

## Reporting Issues

Include:
- Python version
- mdlinkcheck version
- Minimal reproduction steps
- Expected vs actual behavior
