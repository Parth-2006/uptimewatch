import json

import notify


def entry(url, status, code=200):
    return {"timestamp": "2026-12-20T12:00:00+00:00", "url": url, "status": status,
            "status_code": code, "response_time_ms": 120, "error": None}


def test_detect_changes_only_reports_transitions():
    latest = {
        "https://stays-up.com": entry("https://stays-up.com", "UP"),
        "https://stays-down.com": entry("https://stays-down.com", "DOWN", 500),
        "https://went-down.com": entry("https://went-down.com", "DOWN", 500),
        "https://recovered.com": entry("https://recovered.com", "UP"),
    }
    previous = {
        "https://stays-up.com": "UP",
        "https://stays-down.com": "DOWN",
        "https://went-down.com": "UP",
        "https://recovered.com": "DOWN",
    }
    changes = notify.detect_changes(previous, latest)
    assert {c["entry"]["url"]: c["new"] for c in changes} == {
        "https://went-down.com": "DOWN",
        "https://recovered.com": "UP",
    }


def test_new_site_alerts_only_when_down():
    latest = {
        "https://new-ok.com": entry("https://new-ok.com", "UP"),
        "https://new-broken.com": entry("https://new-broken.com", "DOWN", 404),
    }
    changes = notify.detect_changes({}, latest)
    assert [c["entry"]["url"] for c in changes] == ["https://new-broken.com"]


def setup_files(tmp_path, monkeypatch, status):
    history = tmp_path / "history.json"
    history.write_text(json.dumps([entry("https://broken.com", status, 500)]), encoding="utf-8")
    monkeypatch.setenv("RESULTS_FILE", str(history))
    monkeypatch.setenv("WEBHOOK_URL", "https://discord.com/api/webhooks/123/abc")
    return tmp_path / "state.json"


class FakeResponse:
    def __init__(self, status_code):
        self.status_code = status_code


def test_one_alert_then_silence(tmp_path, monkeypatch):
    state = setup_files(tmp_path, monkeypatch, "DOWN")
    calls = []
    monkeypatch.setattr(
        notify.requests, "post", lambda *a, **k: calls.append(k["json"]) or FakeResponse(204)
    )

    notify.main([])
    notify.main([])   # same status again: no new alert
    notify.main([])

    assert len(calls) == 1
    assert "DOWN" in calls[0]["embeds"][0]["title"]
    assert json.loads(state.read_text(encoding="utf-8")) == {"https://broken.com": "DOWN"}


def test_failed_send_is_retried_next_run(tmp_path, monkeypatch):
    state = setup_files(tmp_path, monkeypatch, "DOWN")
    monkeypatch.setattr(notify.requests, "post", lambda *a, **k: FakeResponse(500))
    notify.main([])
    assert json.loads(state.read_text(encoding="utf-8")) == {}   # not marked as alerted

    calls = []
    monkeypatch.setattr(
        notify.requests, "post", lambda *a, **k: calls.append(1) or FakeResponse(204)
    )
    notify.main([])
    assert len(calls) == 1


def test_no_webhook_means_no_crash_and_no_state(tmp_path, monkeypatch):
    state = setup_files(tmp_path, monkeypatch, "DOWN")
    monkeypatch.delenv("WEBHOOK_URL")
    assert notify.main([]) == 0
    assert not state.exists()


def test_slack_payload_shape():
    change = {"entry": entry("https://a.com", "DOWN", 500), "old": "UP", "new": "DOWN"}
    payload = notify.build_payload(change, "https://hooks.slack.com/services/x")
    assert "text" in payload and "DOWN" in payload["text"]
