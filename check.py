#!/usr/bin/env python3
"""UptimeWatch - a simple website uptime checker.

Reads URLs from a file (default: sites.txt), checks each one and prints
whether it is UP or DOWN with the status code and response time.
Exit code: 0 if all sites are up, 1 if any site is down.
"""
import argparse
import json
import sys
import time

import requests

TIMEOUT = 5  # seconds


def load_sites(path):
    """Read URLs from a file, skipping blank lines and # comments."""
    with open(path, encoding="utf-8") as f:
        return [
            line.strip()
            for line in f
            if line.strip() and not line.strip().startswith("#")
        ]


def check_site(url):
    """Fetch one URL and return a result dict. Never raises."""
    start = time.perf_counter()
    try:
        response = requests.get(url, timeout=TIMEOUT)
        elapsed_ms = round((time.perf_counter() - start) * 1000)
        up = response.status_code < 400
        return {
            "url": url,
            "status": "UP" if up else "DOWN",
            "status_code": response.status_code,
            "response_time_ms": elapsed_ms,
            "error": None,
        }
    except requests.exceptions.RequestException as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000)
        return {
            "url": url,
            "status": "DOWN",
            "status_code": None,
            "response_time_ms": elapsed_ms,
            "error": type(exc).__name__,
        }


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
    parser.add_argument("file", nargs="?", default="sites.txt",
                        help="file with one URL per line (default: sites.txt)")
    parser.add_argument("--json", action="store_true",
                        help="print results as JSON instead of a table")
    args = parser.parse_args()

    try:
        sites = load_sites(args.file)
    except FileNotFoundError:
        print(f"Error: file '{args.file}' not found", file=sys.stderr)
        return 2

    results = [check_site(url) for url in sites]

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print_table(results)

    return 1 if any(r["status"] == "DOWN" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
