# UptimeWatch

![Tests](https://github.com/Parth-2006/uptimewatch/actions/workflows/test.yml/badge.svg)
![Monitor](https://github.com/Parth-2006/uptimewatch/actions/workflows/monitor.yml/badge.svg)

An automated website monitor with a public status page and downtime alerts.

**Live status page: https://parth-2006.github.io/uptimewatch/**

Every 30 minutes a GitHub Actions workflow checks the sites listed in `sites.txt`, saves the results to this repo, sends a Discord alert if any site changes status, and redeploys the status page to GitHub Pages. It runs even when my laptop is off.

## How it works
```mermaid
flowchart LR
    A[Schedule<br/>cron every 30 min] --> B[check.py<br/>HTTP checks]
    B --> C[(data/history.json)]
    C --> D[notify.py<br/>compare with data/state.json]
    D -->|status changed| E[Discord / Slack alert]
    C --> F[build_page.py]
    F --> G[site/index.html]
    G --> H[GitHub Pages<br/>public status page]
    C -->|committed back| I[(this repo)]
```

## Features
- Reads URLs from `sites.txt` (change the file, not the code)
- Shows UP/DOWN, HTTP status code and response time; status >= 400, timeouts and connection errors are DOWN and never crash the run
- Exit code `1` if any site is down, `0` if all are up
- Saves every check to a JSON history file (a missing or corrupted file never crashes the script)
- Public status page with current status, last check time, 24-hour uptime and a response-time chart for each site
- Alerts only when a status **changes** (UP to DOWN or DOWN to UP), so there is no spam
- Webhook URL kept in a repository secret, never in the code
- Runs in Docker, tested with pytest, linted with ruff
- Optional `--json` output

## Run locally
```bash
git clone https://github.com/Parth-2006/uptimewatch.git
cd uptimewatch
pip install -r requirements.txt
python check.py
python check.py --json
python build_page.py        # writes site/index.html, open it in a browser
```
Check the exit code with `echo $LASTEXITCODE` (PowerShell), `echo %errorlevel%` (cmd) or `echo $?` (Linux/macOS).

## Run with Docker
```bash
docker build -t uptimewatch .
```
PowerShell:
```powershell
docker run --rm -v ${PWD}/results:/app/results uptimewatch
docker run --rm -e TIMEOUT=2 -v ${PWD}/results:/app/results uptimewatch
docker run --rm -v ${PWD}/sites.txt:/app/sites.txt -v ${PWD}/results:/app/results uptimewatch
```
Linux/macOS/Git Bash: use `-v "$(pwd)/results:/app/results"`. Each run adds new entries to `results/history.json`.

## Set it up yourself
1. **Fork or clone** this repo and edit `sites.txt` (one URL per line).
2. **Enable GitHub Pages:** Settings → Pages → Build and deployment → Source: **GitHub Actions**.
3. **Create a webhook:** in Discord, open Server Settings → Integrations → Webhooks → New Webhook → Copy Webhook URL. (Slack incoming webhooks also work.)
4. **Add it as a secret:** Settings → Secrets and variables → Actions → New repository secret, named `WEBHOOK_URL`.
5. **Allow the workflow to push:** Settings → Actions → General → Workflow permissions → *Read and write permissions*.
6. **Run it:** Actions → Monitor → Run workflow. After it finishes, the status page is live at `https://<your-username>.github.io/<repo-name>/`.
7. Update `STATUS_PAGE_URL` in `.github/workflows/monitor.yml` to your own page URL.

Test your webhook from your laptop first:
```powershell
$env:WEBHOOK_URL = "your-webhook-url"
python notify.py --test
```

## Alerts
`notify.py` compares the latest result of every site with the last known status in `data/state.json`:

| Previous | Now | Alert |
|----------|-----|-------|
| UP | DOWN | 🔴 DOWN message |
| DOWN | UP | 🟢 RECOVERED message |
| same as before | same | none |
| never seen | DOWN | 🔴 DOWN message (once) |
| never seen | UP | none |

If sending fails, the old status is kept so the alert is retried on the next run.

## Configuration
| Variable | Default | Used by | Meaning |
|----------|---------|---------|---------|
| `TIMEOUT` | `5` | check.py | Request timeout in seconds |
| `SITES_FILE` | `sites.txt` | check.py, build_page.py | File with one URL per line |
| `RESULTS_FILE` | `results/history.json` | all | Where the history is stored |
| `STATE_FILE` | `state.json` next to the history | notify.py | Last known status per site |
| `WEBHOOK_URL` | none | notify.py | Discord or Slack webhook (use a secret) |
| `STATUS_PAGE_URL` | none | notify.py | Link added to each alert |
| `OUTPUT_DIR` | `site` | build_page.py | Where the status page is written |

## Workflows
| Workflow | Trigger | What it does |
|----------|---------|--------------|
| `test.yml` | every push and pull request | Runs `ruff` and `pytest` |
| `monitor.yml` | every 30 minutes, or manually | Checks sites, sends alerts, builds the page, commits results, deploys to Pages |

The commit and deploy steps use `if: always()`, so results are saved and the page is updated even when a site is down and the checker exits with 1. Scheduled runs can be delayed by a few minutes.

## Tests
```bash
pip install -r requirements-dev.txt
python -m ruff check .
python -m pytest
```
The tests cover status-code handling, reading `sites.txt`, appending to history, corrupted files, the 24-hour uptime calculation, HTML escaping, and the alert logic (one alert per change, retries after a failed send). None need internet access.

## Screenshots
![Sample output](screenshot.png)
![All sites up](screenshot2.png)

## Project structure
```
check.py                     the checker
build_page.py                generates the status page from the history
notify.py                    sends alerts when a status changes
sites.txt                    URLs to monitor
Dockerfile, .dockerignore    container setup
tests/                       pytest tests
.github/workflows/           test.yml and monitor.yml
data/                        history.json and state.json, saved by the monitor
## Status page and alerts
![Status page, all up](week4-status-up.png)
![Status page, sites down](week4-status-down.png)
![Discord alert](week4-discord-alert.png)
```
