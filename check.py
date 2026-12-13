#!/usr/bin/env python3
"""UptimeWatch - a simple website uptime checker.

Reads URLs from a file, checks each one, prints a table (or JSON) and appends
every result to a history file.

Settings (environment variables, all optional):
    TIMEOUT       request timeout in seconds        (default: 5)
    SITES_FILE    file with one URL per line        (default: sites.txt)
    RESULTS_FILE  JSON file that stores the history (default: results/history.json)

Exit code: 0 if all sites are up, 1 if any site is down, 2 if the sites file is missing.
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

import requests

DEFAULT_TIMEOUT = 5
DEFAULT_SITES_FILE = "sites.txt"
DEFAULT_RESULTS_FILE = os.path.join("results", "history.json")


def get_timeout():
    """Read TIMEOUT from the environment, falling back to the default if invalid."""
    raw = os.environ.get("TIMEOUT", str(DEFAULT_TIMEOUT))
    try:
        value = float(raw)
        if value <= 0:
            raise ValueError
        return value
    except ValueError:
        print(f"Warning: invalid TIMEOUT '{raw}', using {DEFAULT_TIMEOUT}s",
              file=sys.stderr)
        return DEFAULT_TIMEOUT


def load_sites(path):
    """Read URLs from a file, skipping blank lines and # comments."""
    with open(path, encoding="utf-8") as f:
        return [
            line.strip()
            for line in f
            if line.strip() and not line.strip().startswith("#")
        ]


def check_site(url, timeout):
    """Fetch one URL and return a result dict. Never raises."""
    checked_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    start = time.perf_counter()
    try:
        response = requests.get(url, timeout=timeout)
        elapsed_ms = round((time.perf_counter() - start) * 1000)
        up = response.status_code < 400
        return {
            "timestamp": checked_at,
            "url": url,
            "status": "UP" if up else "DOWN",
            "status_code": response.status_code,
            "response_time_ms": elapsed_ms,
            "error": None,
        }
    except requests.exceptions.RequestException as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000)
        return {
            "timestamp": checked_at,
            "url": url,
            "status": "DOWN",
            "status_code": None,
            "response_time_ms": elapsed_ms,
            "error": type(exc).__name__,
        }


def load_history(path):
    """Return the saved history list. Missing or corrupted file -> empty list."""
    if not os.path.exists(path):
        return []
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError("history is not a list")
        return data
    except (json.JSONDecodeError, ValueError, OSError):
        backup = path + ".corrupt"
        try:
            os.replace(path, backup)
            print(f"Warning: results file was unreadable, moved to {backup} "
                  "and started a new one", file=sys.stderr)
        except OSError:
            print("Warning: results file was unreadable, starting a new one",
                  file=sys.stderr)
        return []


def save_results(path, results):
    """Append this run's results to the history file. Never crashes the script."""
    try:
        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        history = load_history(path)
        history.extend(results)
        tmp_path = path + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2)
        os.replace(tmp_path, path)  # write fully, then swap, so no half-written file
    except OSError as exc:
        print(f"Warning: could not save results to {path}: {exc}", file=sys.stderr)


def print_table(results):
    width = max(len("SITE"), *(len(r["url"]) for r in results))
    header = f"{'SITE':<{width}}  {'STATUS':<6}  {'CODE':<5}  {'TIME (ms)':>9}"
    print(header)
    print("-" * len(header))
    for r in results:
        code = r["status_code"] if r["status_code"] is not None else "-"
        line = (
            f"{r['url']:<{width}}  {r['status']:<6}  {str(code):<5}  "
            f"{r['response_time_ms']:>9}"
        )
        if r["error"]:
            line += f"  ({r['error']})"
        print(line)
    down = sum(1 for r in results if r["status"] == "DOWN")
    print(f"\n{len(results) - down}/{len(results)} sites up")


def main():
    parser = argparse.ArgumentParser(description="Check if websites are up.")
    parser.add_argument("file", nargs="?",
                        default=os.environ.get("SITES_FILE", DEFAULT_SITES_FILE),
                        help="file with one URL per line "
                             "(default: $SITES_FILE or sites.txt)")
    parser.add_argument("--json", action="store_true",
                        help="print results as JSON instead of a table")
    args = parser.parse_args()

    try:
        sites = load_sites(args.file)
    except FileNotFoundError:
        print(f"Error: file '{args.file}' not found", file=sys.stderr)
        return 2

    timeout = get_timeout()
    results = [check_site(url, timeout) for url in sites]

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print_table(results)

    save_results(os.environ.get("RESULTS_FILE", DEFAULT_RESULTS_FILE), results)

    return 1 if any(r["status"] == "DOWN" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
