"""Accepting a changed figure is a confirmed act, and it leaves an audit trail."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import accept_change


def test_a_number_inside_a_longer_number_is_not_the_figure(monkeypatch):
    monkeypatch.setattr(accept_change, "http", lambda url: "<p>fare 1765 and 7650 and a time 7:65</p>")
    result = accept_change.figures_on_page("https://example/page", ["Rs 765"])
    assert result[0]["found"] == []


def test_a_figure_standing_on_its_own_is_found(monkeypatch):
    monkeypatch.setattr(accept_change, "http", lambda url: "<p>Sleeper Rs 765 per adult</p>")
    result = accept_change.figures_on_page("https://example/page", ["Rs 765"])
    assert result[0]["found"] == ["765"]
    assert result[0]["missing"] == []


def test_an_unreadable_page_reports_the_error_rather_than_passing(monkeypatch):
    def boom(url):
        raise RuntimeError("network down")
    monkeypatch.setattr(accept_change, "http", boom)
    result = accept_change.figures_on_page("https://example/page", ["Rs 765"])
    assert result[0]["found"] is None
    assert "network down" in result[0]["error"]


def test_nothing_is_written_without_confirm(tmp_path, monkeypatch, capsys):
    costs = {"destinations": {"x": {"transport": [{"source": {"url": "https://example/page", "retrieved_at": "2026-12-16"},
                                                     "published": [{"label": "Sleeper", "text": "Rs 765"}]}]}}}
    path = tmp_path / "costs.json"
    path.write_text(json.dumps(costs))
    monkeypatch.setattr(accept_change, "COSTS", path)
    monkeypatch.setattr(accept_change, "AUDIT", tmp_path / "audit.json")
    monkeypatch.setattr(accept_change, "http", lambda url: "<p>Rs 810 now</p>")
    monkeypatch.setattr(sys, "argv", ["accept_change.py", "--destination", "x", "--category", "transport"])
    assert accept_change.main() == 0
    assert "NOT FOUND" in capsys.readouterr().out
    assert json.loads(path.read_text())["destinations"]["x"]["transport"][0]["published"][0]["text"] == "Rs 765"


def test_an_acceptance_without_confirm_is_refused(tmp_path, monkeypatch, capsys):
    costs = {"destinations": {"x": {"transport": [{"source": {"url": "https://example/page", "retrieved_at": "2026-12-16"},
                                                     "published": [{"label": "Sleeper", "text": "Rs 765"}]}]}}}
    path = tmp_path / "costs.json"
    path.write_text(json.dumps(costs))
    monkeypatch.setattr(accept_change, "COSTS", path)
    monkeypatch.setattr(accept_change, "AUDIT", tmp_path / "audit.json")
    monkeypatch.setattr(accept_change, "http", lambda url: "<p>Rs 810 now</p>")
    monkeypatch.setattr(sys, "argv", ["accept_change.py", "--destination", "x", "--category", "transport",
                                      "--accept", "Rs 810", "--replaces", "Rs 765"])
    assert accept_change.main() == 0
    assert "nothing written" in capsys.readouterr().out
    assert json.loads(path.read_text())["destinations"]["x"]["transport"][0]["published"][0]["text"] == "Rs 765"


def test_confirm_writes_the_new_figure_and_audits_the_old_one(tmp_path, monkeypatch):
    costs = {"destinations": {"x": {"transport": [{"source": {"url": "https://example/page", "retrieved_at": "2026-12-16"},
                                                     "published": [{"label": "Sleeper", "text": "Rs 765"}]}]}}}
    path = tmp_path / "costs.json"
    path.write_text(json.dumps(costs))
    audit = tmp_path / "audit.json"
    monkeypatch.setattr(accept_change, "COSTS", path)
    monkeypatch.setattr(accept_change, "AUDIT", audit)
    monkeypatch.setattr(accept_change, "http", lambda url: "<p>Rs 810 now</p>")
    monkeypatch.setattr(sys, "argv", ["accept_change.py", "--destination", "x", "--category", "transport",
                                      "--accept", "Rs 810", "--replaces", "Rs 765", "--confirm"])
    accept_change.main()
    entry = json.loads(path.read_text())["destinations"]["x"]["transport"][0]
    assert entry["published"][0]["text"] == "Rs 810"
    assert entry["published"][0]["accepted_from"] == "Rs 765"
    changes = json.loads(audit.read_text())["changes"]
    assert changes[0]["old"] == "Rs 765" and changes[0]["new"] == "Rs 810"
