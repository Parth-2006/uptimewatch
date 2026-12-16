import json

import requests

import check


class FakeResponse:
    def __init__(self, status_code):
        self.status_code = status_code


def test_invalid_url_is_down():
    # "not-a-url" has no scheme, so requests raises a RequestException (no network needed)
    result = check.check_site("not-a-url", timeout=1)
    assert result["status"] == "DOWN"
    assert result["status_code"] is None
    assert result["error"] is not None


def test_connection_error_is_down_without_crashing(monkeypatch):
    def boom(*args, **kwargs):
        raise requests.exceptions.ConnectionError("no route")

    monkeypatch.setattr(check.requests, "get", boom)
    result = check.check_site("https://example.com", timeout=1)
    assert result["status"] == "DOWN"
    assert result["error"] == "ConnectionError"


def test_status_code_threshold(monkeypatch):
    expected = {200: "UP", 301: "UP", 399: "UP", 400: "DOWN", 404: "DOWN", 500: "DOWN"}
    for code, status in expected.items():
        monkeypatch.setattr(
            check.requests, "get", lambda *a, _c=code, **k: FakeResponse(_c)
        )
        assert check.check_site("https://example.com", timeout=1)["status"] == status


def test_load_sites_skips_blank_lines_and_comments(tmp_path):
    sites_file = tmp_path / "sites.txt"
    sites_file.write_text(
        "# my sites\nhttps://a.com\n\n   \nhttps://b.com\n# https://c.com\n",
        encoding="utf-8",
    )
    assert check.load_sites(str(sites_file)) == ["https://a.com", "https://b.com"]


def test_save_results_appends_instead_of_overwriting(tmp_path):
    path = str(tmp_path / "results" / "history.json")
    first = [{"url": "https://a.com", "status": "UP"}]
    second = [{"url": "https://b.com", "status": "DOWN"}]

    check.save_results(path, first)
    check.save_results(path, second)

    with open(path, encoding="utf-8") as f:
        history = json.load(f)
    assert history == first + second


def test_corrupted_history_does_not_crash(tmp_path):
    path = tmp_path / "history.json"
    path.write_text("{ this is not json", encoding="utf-8")

    check.save_results(str(path), [{"url": "https://a.com", "status": "UP"}])

    assert json.loads(path.read_text(encoding="utf-8")) == [
        {"url": "https://a.com", "status": "UP"}
    ]
    assert (tmp_path / "history.json.corrupt").exists()


def test_invalid_timeout_falls_back_to_default(monkeypatch):
    monkeypatch.setenv("TIMEOUT", "abc")
    assert check.get_timeout() == check.DEFAULT_TIMEOUT
    monkeypatch.setenv("TIMEOUT", "2")
    assert check.get_timeout() == 2.0
