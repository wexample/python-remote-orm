# remote-orm

Version: 1.1.0

## Table of Contents

- [Introduction](#introduction)
- [Install](#install)
- [Tests](#tests)
- [Roadmap](#roadmap)
- [Status Compatibility](#status-compatibility)
- [Useful Links](#useful-links)

`wexample-remote-orm` keeps the requests a Python process makes to the services of others, a row each, in the table a Symfony application keeps its own in (`remote_traffic_call`, from `symfony-remote-traffic`): one table, one traffic console, whichever language asked. It also leaves what the remotes signal — failures, anomalies, recoveries — in the table `symfony-monitoring` turns into incidents (`monitoring_pending_signal`).

Both tables are declared by the Symfony packages; this one writes them through the entities generated from their export.

It is what a process adds when it wants its calls kept. A package that makes API calls depends on `wexample-remote` alone, which tells the calls and keeps nothing.

## Installation

```bash
pip install wexample-remote-orm
```

Requires Python >=3.10.

## Tests

This project uses `pytest` for testing and `pytest-cov` for code coverage analysis.

### Installation

First, install the required testing dependencies:
```bash
.venv/bin/python -m pip install pytest pytest-cov
```

### Basic Usage

Run all tests with coverage:
```bash
.venv/bin/python -m pytest --cov --cov-report=html
```

### Common Commands
```bash
# Run tests with coverage for a specific module
.venv/bin/python -m pytest --cov=your_module

# Show which lines are not covered
.venv/bin/python -m pytest --cov=your_module --cov-report=term-missing

# Generate an HTML coverage report
.venv/bin/python -m pytest --cov=your_module --cov-report=html

# Combine terminal and HTML reports
.venv/bin/python -m pytest --cov=your_module --cov-report=term-missing --cov-report=html

# Run specific test file with coverage
.venv/bin/python -m pytest tests/test_file.py --cov=your_module --cov-report=term-missing
```

### Viewing HTML Reports

After generating an HTML report, open `htmlcov/index.html` in your browser to view detailed line-by-line coverage information.

### Coverage Threshold

To enforce a minimum coverage percentage:
```bash
.venv/bin/python -m pytest --cov=your_module --cov-fail-under=80
```

This will cause the test suite to fail if coverage drops below 80%.

## Known Limitations & Roadmap

Current limitations and planned features are tracked in the GitHub issues.

See the [project roadmap](https://github.com/wexample/python-remote-orm/issues) for upcoming features and improvements.

## Status & Compatibility

**Maturity**: Production-ready

**Python Support**: >=3.10

**OS Support**: Linux, macOS, Windows

**Status**: Actively maintained

## Useful Links

- **Homepage**: https://github.com/wexample/python-remote-orm
- **Issue Tracker**: https://github.com/wexample/python-remote-orm/issues
- **Discussions**: https://github.com/wexample/python-remote-orm/discussions
- **PyPI**: [pypi.org/project/wexample-remote-orm](https://pypi.org/project/wexample-remote-orm/)
