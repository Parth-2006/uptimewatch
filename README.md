# UptimeWatch

![Tests](https://github.com/Parth-2006/uptimewatch/actions/workflows/test.yml/badge.svg)
![Monitor](https://github.com/Parth-2006/uptimewatch/actions/workflows/monitor.yml/badge.svg)

A Python-based website uptime monitoring tool that checks whether websites are accessible and measures their response times. It records every check in a JSON history file, supports Docker, and uses GitHub Actions for automated testing and scheduled monitoring.

## Features

- Reads website URLs from `sites.txt` without requiring code changes.
- Checks website availability and measures response time in milliseconds.
- Displays UP/DOWN status and HTTP response codes.
- Treats HTTP status codes >= 400 as DOWN.
- Handles timeouts and connection errors without crashing.
- Returns exit code `1` if any website is down and `0` if all websites are up.
- Stores monitoring results in a JSON history file.
- Handles missing or corrupted history files.
- Supports configuration through environment variables.
- Runs inside Docker with configurable volumes.
- Includes automated unit tests using pytest and linting using Ruff.
- Uses GitHub Actions for automated testing and scheduled monitoring.
- Supports optional JSON output using `--json`.

## Project Structure

```text
uptimewatch/
│
├── .github/
│   └── workflows/
│       ├── test.yml
│       └── monitor.yml
│
├── tests/
│   └── test_check.py
│
├── data/
│   └── history.json
│
├── check.py
├── sites.txt
├── Dockerfile
├── .dockerignore
├── requirements.txt
├── requirements-dev.txt
├── pytest.ini
├── ruff.toml
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.12 or later
- Git
- Docker (optional)

### Run Locally

Clone the repository:

```bash
git clone https://github.com/Parth-2006/uptimewatch.git
cd uptimewatch
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the uptime checker:

```bash
python check.py
```

For JSON output:

```bash
python check.py --json
```

Check the exit code:

**PowerShell:**
```powershell
echo $LASTEXITCODE
```

**Windows CMD:**
```cmd
echo %errorlevel%
```

**Linux/macOS:**
```bash
echo $?
```

## Run with Docker

Build the Docker image:

```bash
docker build -t uptimewatch .
```

Run the container and store monitoring results on your machine.

**PowerShell:**

```powershell
docker run --rm -v ${PWD}/results:/app/results uptimewatch
```

**Linux/macOS/Git Bash:**

```bash
docker run --rm -v "$(pwd)/results:/app/results" uptimewatch
```

### Change the Timeout

The timeout can be changed without rebuilding the image:

```powershell
docker run --rm -e TIMEOUT=2 -v ${PWD}/results:/app/results uptimewatch
```

### Use a Custom Sites File

```powershell
docker run --rm -v ${PWD}/sites.txt:/app/sites.txt -v ${PWD}/results:/app/results uptimewatch
```

Each execution appends new monitoring results to `results/history.json` instead of replacing previous records.

## Configuration

The application supports the following environment variables:

| Variable | Default | Description |
|---|---|---|
| `TIMEOUT` | `5` | Request timeout in seconds |
| `SITES_FILE` | `sites.txt` | File containing website URLs |
| `RESULTS_FILE` | `results/history.json` | Location where monitoring history is stored |

## GitHub Actions Automation

The project uses GitHub Actions for continuous integration and automated website monitoring.

| Workflow | Trigger | Purpose |
|---|---|---|
| Tests | Every push and pull request | Runs Ruff linting and pytest |
| Monitor | Every 30 minutes or manual execution | Checks websites and commits results to `data/history.json` |

### Monitoring Schedule

The monitoring workflow uses the following cron expression:

```yaml
7,37 * * * *
```

This schedules monitoring at 7 and 37 minutes past every hour.

The workflow also supports manual execution through the **Actions** tab using the **Run workflow** option.

The commit step uses `if: always()` so monitoring results are saved even when the checker detects a website outage and exits with code `1`.

Scheduled workflow execution may occasionally be delayed by GitHub Actions.

### Monitoring History

All automated monitoring results are stored in:

[`data/history.json`](data/history.json)

Each record contains:

- Timestamp
- Website URL
- UP/DOWN status
- HTTP status code
- Response time in milliseconds
- Error information, if applicable

## Testing

Install development dependencies:

```bash
pip install -r requirements-dev.txt
```

Run Ruff:

```bash
python -m ruff check .
```

Run pytest:

```bash
python -m pytest -v
```

The test suite covers:

- Invalid URLs
- HTTP status-code thresholds
- Reading website URLs from `sites.txt`
- Skipping blank lines and comments
- Appending results to monitoring history
- Missing or corrupted history files
- Invalid configuration settings

The tests do not require an internet connection.

## Example Monitoring Result

An example entry from the monitoring history:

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

## Exit Codes

| Exit Code | Meaning |
|---|---|
| `0` | All websites are UP |
| `1` | At least one website is DOWN |
| `2` | Sites file not found |

## Screenshots

### Application Output

**Sample monitoring output**

![Sample Output](screenshot.png)

**All websites up**

![All Sites Up](screenshot2.png)

### Week 2 – Docker and Monitoring History

**Docker build and execution**

![Week 2 Docker Build](week2-build.png)

**Monitoring history**

![Week 2 History](week2-history.png)

### Week 3 – GitHub Actions Automation

**GitHub Actions workflow runs**

![Week 3 Actions](week3-actions.png)

**Monitor workflow execution steps**

![Week 3 Monitor Steps](week3-monitor-steps.png)

**Automated monitoring history**

![Week 3 History](week3-history.png)

## Future Improvements

- Add a web dashboard to visualize uptime statistics.
- Generate uptime percentage and availability reports.
- Add email or messaging notifications when a website goes down.
- Support configurable monitoring intervals.
- Store historical monitoring data in a database.

---

**Built with Python, Docker, pytest, Ruff and GitHub Actions.**
