from datetime import datetime, timedelta, timezone

import build_page

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)


def entry(url, status, hours_ago, ms=100, code=200):
    when = (NOW - timedelta(hours=hours_ago)).isoformat(timespec="seconds")
    return {"timestamp": when, "url": url, "status": status, "status_code": code,
            "response_time_ms": ms, "error": None}


def test_uptime_only_counts_last_24_hours():
    entries = [
        entry("https://a.com", "UP", 1),
        entry("https://a.com", "DOWN", 2),
        entry("https://a.com", "DOWN", 30),   # older than 24h, must be ignored
    ]
    assert build_page.uptime_percent(entries, NOW) == 50.0


def test_uptime_is_none_without_recent_checks():
    assert build_page.uptime_percent([], NOW) is None
    assert build_page.uptime_percent([entry("https://a.com", "UP", 48)], NOW) is None


def test_rows_follow_sites_file_order_and_mark_new_sites_pending():
    history = [entry("https://b.com", "UP", 1), entry("https://a.com", "DOWN", 1, code=500)]
    rows = build_page.build_sites(history, ["https://a.com", "https://b.com", "https://c.com"], NOW)
    assert [r["url"] for r in rows] == ["https://a.com", "https://b.com", "https://c.com"]
    assert [r["status"] for r in rows] == ["DOWN", "UP", "PENDING"]


def test_page_banner_reflects_status():
    up_rows = build_page.build_sites([entry("https://a.com", "UP", 1)], ["https://a.com"], NOW)
    assert "All systems operational" in build_page.render_html(up_rows, NOW)

    down_rows = build_page.build_sites([entry("https://a.com", "DOWN", 1)], ["https://a.com"], NOW)
    page = build_page.render_html(down_rows, NOW)
    assert "1 of 1 sites are down" in page
    assert 'class="down"' in page


def test_page_escapes_html_in_urls():
    evil = "https://x.com/<script>alert(1)</script>"
    rows = build_page.build_sites([entry(evil, "UP", 1)], [evil], NOW)
    page = build_page.render_html(rows, NOW)
    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;" in page


def test_main_writes_index_html(tmp_path, monkeypatch):
    history = tmp_path / "history.json"
    history.write_text("not json at all", encoding="utf-8")   # broken file must not crash
    monkeypatch.setenv("RESULTS_FILE", str(history))
    monkeypatch.setenv("SITES_FILE", str(tmp_path / "missing.txt"))
    monkeypatch.setenv("OUTPUT_DIR", str(tmp_path / "site"))

    assert build_page.main() == 0
    assert "Waiting for the first check" in (tmp_path / "site" / "index.html").read_text(
        encoding="utf-8"
    )
