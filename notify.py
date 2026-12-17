#!/usr/bin/env python3
"""Send a webhook alert (Discord or Slack) when a site changes status.

Compares the latest result for every site with the last known status stored in a
small state file, so you only get a message when something CHANGES (UP -> DOWN or
DOWN -> UP), not on every 30-minute run.

Settings (environment variables):
    WEBHOOK_URL      Discord or Slack webhook URL (use a GitHub secret; required)
    RESULTS_FILE     history file written by check.py (default: results/history.json)
    STATE_FILE       last known status per site (default: state.json next to the history)
    STATUS_PAGE_URL  optional link added to every alert

Usage:
    python notify.py           check for changes and send alerts
    python notify.py --test    send one test message to the webhook
"""
import argparse
import json
import os
import sys

import requests

from check import DEFAULT_RESULTS_FILE

SEND_TIMEOUT = 10
RED = 15158332
GREEN = 3066993


def read_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return default


def write_json(path, data):
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, sort_keys=True)


def latest_by_url(history):
    """The most recent entry for every URL (the last one in the file wins)."""
    latest = {}
    if isinstance(history, list):
        for entry in history:
            if isinstance(entry, dict) and entry.get("url") and entry.get("status"):
                latest[entry["url"]] = entry
    return latest


def detect_changes(previous, latest):
    """Return the entries whose status changed since the last run.

    A site we have never seen before only alerts if it is DOWN, so adding a broken
    URL gives one alert, while adding a healthy one stays quiet.
    """
    changes = []
    for url, entry in latest.items():
        new = entry["status"]
        old = previous.get(url)
        if old is None:
            if new == "DOWN":
                changes.append({"entry": entry, "old": None, "new": new})
        elif old != new:
            changes.append({"entry": entry, "old": old, "new": new})
    return changes


def describe(entry):
    if entry.get("status_code") is not None:
        text = f"HTTP {entry['status_code']}"
    else:
        text = entry.get("error") or "no response"
    if entry.get("status") == "UP" and entry.get("response_time_ms") is not None:
        text += f", {entry['response_time_ms']} ms"
    return text


def build_payload(change, webhook_url, page_url=""):
    entry = change["entry"]
    is_down = change["new"] == "DOWN"
    title = f"{'🔴 DOWN' if is_down else '🟢 RECOVERED'}: {entry['url']}"
    lines = [describe(entry), f"Checked at {entry.get('timestamp', 'unknown time')}"]
    if page_url:
        lines.append(f"Status page: {page_url}")
    body = "\n".join(lines)

    if "slack.com" in webhook_url:
        return {"text": f"*{title}*\n{body}"}
    return {
        "username": "UptimeWatch",
        "embeds": [{"title": title, "description": body, "color": RED if is_down else GREEN}],
    }


def send(webhook_url, payload):
    """POST to the webhook. Returns True on success, never raises."""
    try:
        response = requests.post(webhook_url, json=payload, timeout=SEND_TIMEOUT)
        if response.status_code < 300:
            return True
        print(f"Webhook returned HTTP {response.status_code}", file=sys.stderr)
    except requests.exceptions.RequestException as exc:
        print(f"Webhook request failed: {type(exc).__name__}", file=sys.stderr)
    return False


def main(argv=None):
    parser = argparse.ArgumentParser(description="Alert when a site changes status.")
    parser.add_argument("--test", action="store_true", help="send a test message and exit")
    args = parser.parse_args(argv)

    webhook_url = os.environ.get("WEBHOOK_URL", "").strip()
    if not webhook_url:
        print("WEBHOOK_URL is not set, skipping alerts")
        return 0
    page_url = os.environ.get("STATUS_PAGE_URL", "")

    if args.test:
        fake = {"entry": {"url": "https://example.com", "status": "DOWN", "status_code": 500,
                          "timestamp": "test message"}, "old": "UP", "new": "DOWN"}
        ok = send(webhook_url, build_payload(fake, webhook_url, page_url))
        print("Test message sent" if ok else "Test message failed")
        return 0 if ok else 1

    results_file = os.environ.get("RESULTS_FILE", DEFAULT_RESULTS_FILE)
    state_file = os.environ.get(
        "STATE_FILE", os.path.join(os.path.dirname(results_file), "state.json")
    )

    latest = latest_by_url(read_json(results_file, []))
    previous = read_json(state_file, {})
    if not isinstance(previous, dict):
        previous = {}

    new_state = {url: entry["status"] for url, entry in latest.items()}
    for change in detect_changes(previous, latest):
        url = change["entry"]["url"]
        if send(webhook_url, build_payload(change, webhook_url, page_url)):
            print(f"Alert sent: {url} is {change['new']}")
        elif url in previous:
            new_state[url] = previous[url]   # keep old status so we retry next run
        else:
            del new_state[url]               # never alerted, so retry next run

    write_json(state_file, new_state)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # alerts must never break the monitor workflow
        print(f"notify.py error: {exc}", file=sys.stderr)
        sys.exit(0)
