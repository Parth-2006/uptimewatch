#!/usr/bin/env python3
"""Generate a static status page (site/index.html) from the history file.

Settings (environment variables, all optional):
    RESULTS_FILE  history file written by check.py   (default: results/history.json)
    SITES_FILE    sites to show, in this order        (default: sites.txt)
    OUTPUT_DIR    folder the page is written to       (default: site)
"""
import html
import json
import os
import sys
from datetime import datetime, timedelta, timezone

from check import DEFAULT_RESULTS_FILE, DEFAULT_SITES_FILE, load_sites

WINDOW_HOURS = 24
SPARK_POINTS = 48

CSS = """
:root { --bg:#f6f8fa; --card:#fff; --text:#1f2328; --muted:#656d76; --line:#d0d7de;
        --up:#1a7f37; --up-bg:#dafbe1; --down:#cf222e; --down-bg:#ffebe9;
        --wait:#656d76; --wait-bg:#eaeef2; }
@media (prefers-color-scheme: dark) {
  :root { --bg:#0d1117; --card:#161b22; --text:#e6edf3; --muted:#8b949e; --line:#30363d;
          --up:#3fb950; --up-bg:#12261e; --down:#f85149; --down-bg:#2d1214;
          --wait:#8b949e; --wait-bg:#21262d; }
}
* { box-sizing: border-box; }
body { margin:0; background:var(--bg); color:var(--text);
       font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif; }
main { max-width:820px; margin:0 auto; padding:32px 16px 48px; }
h1 { margin:0 0 4px; font-size:1.6rem; }
.sub { color:var(--muted); margin:0 0 24px; }
.banner { padding:16px 20px; border-radius:10px; font-weight:600; margin-bottom:24px; }
.banner.up { background:var(--up-bg); color:var(--up); }
.banner.down { background:var(--down-bg); color:var(--down); }
.banner.wait { background:var(--wait-bg); color:var(--wait); }
ul { list-style:none; margin:0; padding:0; display:grid; gap:12px; }
li { display:flex; align-items:center; gap:16px; background:var(--card);
     border:1px solid var(--line); border-left:6px solid var(--wait);
     border-radius:10px; padding:14px 16px; }
li.up { border-left-color:var(--up); }
li.down { border-left-color:var(--down); }
.info { flex:1; min-width:0; }
.info a, .info .name { color:var(--text); font-weight:600; text-decoration:none;
                       word-break:break-all; }
.info a:hover { text-decoration:underline; }
small { display:block; color:var(--muted); font-size:.82rem; }
.spark svg { display:block; }
.uptime { text-align:right; min-width:84px; font-weight:600; }
.badge { padding:2px 10px; border-radius:999px; font-size:.8rem; font-weight:700;
         background:var(--wait-bg); color:var(--wait); }
li.up .badge { background:var(--up-bg); color:var(--up); }
li.down .badge { background:var(--down-bg); color:var(--down); }
footer { margin-top:28px; color:var(--muted); font-size:.85rem; }
@media (max-width:600px) { li { flex-wrap:wrap; } .spark { order:5; } }
"""


def parse_time(value):
    """Parse an ISO timestamp into an aware datetime, or None if it is invalid."""
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def read_history(path):
    """Return the history list; a missing or broken file gives an empty list."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return []
    return data if isinstance(data, list) else []


def group_by_url(history):
    groups = {}
    for entry in history:
        if isinstance(entry, dict) and entry.get("url"):
            groups.setdefault(entry["url"], []).append(entry)
    return groups


def uptime_percent(entries, now, hours=WINDOW_HOURS):
    """Share of UP checks in the last `hours` hours, or None if there are none."""
    cutoff = now - timedelta(hours=hours)
    recent = []
    for entry in entries:
        checked = parse_time(entry.get("timestamp"))
        if checked is not None and checked >= cutoff:
            recent.append(entry)
    if not recent:
        return None
    up = sum(1 for entry in recent if entry.get("status") == "UP")
    return round(up / len(recent) * 100, 1)


def build_sites(history, site_urls, now):
    """Turn raw history into one summary row per site."""
    groups = group_by_url(history)
    urls = site_urls or list(groups)
    rows = []
    for url in urls:
        entries = groups.get(url, [])
        if not entries:
            rows.append({"url": url, "status": "PENDING", "status_code": None,
                         "last_check": None, "response_time_ms": None,
                         "uptime": None, "spark": [], "error": None})
            continue
        last = entries[-1]
        spark = [
            e["response_time_ms"]
            for e in entries[-SPARK_POINTS:]
            if e.get("status") == "UP" and isinstance(e.get("response_time_ms"), (int, float))
        ]
        rows.append({
            "url": url,
            "status": last.get("status", "UNKNOWN"),
            "status_code": last.get("status_code"),
            "last_check": last.get("timestamp"),
            "response_time_ms": last.get("response_time_ms"),
            "uptime": uptime_percent(entries, now),
            "spark": spark,
            "error": last.get("error"),
        })
    return rows


def sparkline_svg(values, width=120, height=28):
    """A tiny inline SVG line chart of recent response times."""
    if len(values) < 2:
        return ""
    low, high = min(values), max(values)
    span = (high - low) or 1
    step = width / (len(values) - 1)
    points = " ".join(
        f"{i * step:.1f},{height - 3 - (v - low) / span * (height - 6):.1f}"
        for i, v in enumerate(values)
    )
    return (
        f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="Response time, last {len(values)} checks">'
        f'<polyline fill="none" stroke="currentColor" stroke-width="1.6" '
        f'stroke-linejoin="round" points="{points}"/></svg>'
    )


def format_time(value):
    parsed = parse_time(value)
    return parsed.strftime("%Y-%m-%d %H:%M UTC") if parsed else "never"


def render_row(row):
    css = {"UP": "up", "DOWN": "down"}.get(row["status"], "wait")
    url = html.escape(row["url"], quote=True)
    if row["url"].startswith(("http://", "https://")):
        name = f'<a href="{url}" rel="noopener">{url}</a>'
    else:
        name = f'<span class="name">{url}</span>'

    details = [f"Last checked {format_time(row['last_check'])}"]
    if row["status_code"] is not None:
        details.append(f"HTTP {row['status_code']}")
    if row["error"]:
        details.append(html.escape(str(row["error"])))
    if row["response_time_ms"] is not None:
        details.append(f"{row['response_time_ms']} ms")

    uptime = "n/a" if row["uptime"] is None else f"{row['uptime']}%"
    return (
        f'<li class="{css}">'
        f'<div class="info">{name}<small>{" · ".join(details)}</small></div>'
        f'<div class="spark" style="color:var(--muted)">{sparkline_svg(row["spark"])}</div>'
        f'<div class="uptime">{uptime}<small>{WINDOW_HOURS}h uptime</small></div>'
        f'<span class="badge">{html.escape(row["status"])}</span>'
        "</li>"
    )


def render_html(rows, now):
    down = sum(1 for r in rows if r["status"] == "DOWN")
    known = sum(1 for r in rows if r["status"] in ("UP", "DOWN"))
    if not known:
        banner_css, banner = "wait", "Waiting for the first check"
    elif down:
        banner_css = "down"
        banner = f"{down} of {known} sites are down"
    else:
        banner_css, banner = "up", "All systems operational"

    items = "\n".join(render_row(row) for row in rows)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>UptimeWatch Status</title>
<style>{CSS}</style>
</head>
<body>
<main>
<h1>UptimeWatch Status</h1>
<p class="sub">Automated checks every 30 minutes</p>
<div class="banner {banner_css}">{banner}</div>
<ul>
{items}
</ul>
<footer>Page generated {format_time(now.isoformat())}.
Source: <a href="https://github.com/Parth-2006/uptimewatch">github.com/Parth-2006/uptimewatch</a></footer>
</main>
</body>
</html>
"""


def main():
    history = read_history(os.environ.get("RESULTS_FILE", DEFAULT_RESULTS_FILE))
    try:
        site_urls = load_sites(os.environ.get("SITES_FILE", DEFAULT_SITES_FILE))
    except OSError:
        site_urls = []

    now = datetime.now(timezone.utc)
    rows = build_sites(history, site_urls, now)

    out_dir = os.environ.get("OUTPUT_DIR", "site")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "index.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(render_html(rows, now))
    print(f"Wrote {out_path} with {len(rows)} sites")
    return 0


if __name__ == "__main__":
    sys.exit(main())
