# UptimeWatch

![Tests](https://github.com/Parth-2006/uptimewatch/actions/workflows/test.yml/badge.svg)
![Monitor](https://github.com/Parth-2006/uptimewatch/actions/workflows/monitor.yml/badge.svg)

A small Python tool that checks whether websites are up and how fast they respond. It saves every check to a history file, runs in Docker, and is automated with GitHub Actions, which checks the sites every 30 minutes and commits the results back to this repo.

## Features
- Reads URLs from `sites.txt` (change the file, not the code)
- Shows UP/DOWN, HTTP status code and response time in milliseconds
- Treats status codes >= 400 as DOWN; timeouts and connection errors are also DOWN and never crash the run
- Exit code `1` if any site is down, `0` if all are up
- Appends every check to a JSON history file (a missing or corrupted file never crashes the script)
- Configurable through environment variables
- Runs in Docker with volumes for config and results
- Unit tests (pytest) and linting (ruff) on every push
- Scheduled monitoring with GitHub Actions
- Optional `--json` output

## Run locally
```bash
git clone https://github.com/Parth-2006/uptimewatch.git
cd uptimewatch
pip install -r requirements.txt
python check.py
python check.py --json
```
Check the exit code with `echo $LASTEXITCODE` (PowerShell), `echo %errorlevel%` (cmd) or `echo $?` (Linux/macOS).

## Run with Docker
Build the image:
```bash
docker build -t uptimewatch .
```

Run it and keep the results on your machine through a volume.

PowerShell:
```powershell
docker run --rm -v ${PWD}/results:/app/results uptimewatch
```
Linux/macOS/Git Bash:
```bash
docker run --rm -v "$(pwd)/results:/app/results" uptimewatch
```

Change the timeout without rebuilding:
```powershell
docker run --rm -e TIMEOUT=2 -v ${PWD}/results:/app/results uptimewatch
```

Use your own `sites.txt` without rebuilding:
```powershell
docker run --rm -v ${PWD}/sites.txt:/app/sites.txt -v ${PWD}/results:/app/results uptimewatch
```

Each run adds new entries to `results/history.json` instead of replacing the old ones.

## Configuration
| Variable | Default | Meaning |
|----------|---------|---------|
| `TIMEOUT` | `5` | Request timeout in seconds |
| `SITES_FILE` | `sites.txt` | File with one URL per line |
| `RESULTS_FILE` | `results/history.json` | Where the history is stored |

## Automation (GitHub Actions)
| Workflow | Trigger | What it does |
|----------|---------|--------------|
| `test.yml` | every push and pull request | Runs `ruff` and `pytest` |
| `monitor.yml` | every 30 minutes, or manually via *Run workflow* | Runs the checker and commits results to `data/history.json` |

The monitor's commit step uses `if: always()`, so results are saved even when a site is down and the checker exits with code 1. Scheduled runs can be delayed by a few minutes.

Results saved by the monitor are in [`data/history.json`](data/history.json).

## Tests
```bash
pip install -r requirements-dev.txt
python -m ruff check .
python -m pytest
```
The tests cover invalid URLs, the status-code threshold, reading `sites.txt` (skipping blanks and comments), appending to history, a corrupted history file and invalid settings. None of them need internet access.

## Example history entry
```json
{
  "timestamp": "2026-12-13T09:15:03+00:00",
  "url": "https://this-site-does-not-exist-12345.com",
  "status": "DOWN",
  "status_code": null,
  "response_time_ms": 41,
  "error": "ConnectionError"
}
```

## Screenshots
![Sample output](screenshot.png)
![All sites up](screenshot2.png)

## Exit codes
| Code | Meaning |
|------|---------|
| 0 | All sites are up |
| 1 | At least one site is down |
| 2 | Sites file not found |

## Project structure
```
check.py                     the checker
sites.txt                    URLs to monitor
Dockerfile, .dockerignore    container setup
tests/test_check.py          pytest tests
.github/workflows/           test.yml and monitor.yml
data/history.json            history saved by the scheduled monitor
```
