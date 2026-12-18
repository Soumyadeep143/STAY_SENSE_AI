"""The verifier must not call a figure present because it hides inside a longer number."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import verify_sources


def test_a_figure_inside_a_longer_number_is_not_present(monkeypatch):
    monkeypatch.setattr(verify_sources, "page_text", lambda url: ("<p>fare 1765 and 7650 and 17650</p>", ""))
    result = verify_sources.classify("https://example/page", ["Rs 765"])
    assert result["status"] == "changed"
    assert result["figures"][0]["status"] == "changed"


def test_a_figure_standing_alone_is_present(monkeypatch):
    monkeypatch.setattr(verify_sources, "page_text", lambda url: ("<p>Sleeper Rs 765 per adult</p>", ""))
    result = verify_sources.classify("https://example/page", ["Rs 765"])
    assert result["status"] == "unchanged"


def test_a_missing_page_is_withdrawn_and_a_failure_is_unreadable(monkeypatch):
    monkeypatch.setattr(verify_sources, "page_text", lambda url: (None, "withdrawn"))
    assert verify_sources.classify("https://example/gone", ["Rs 1"])["status"] == "withdrawn"
    monkeypatch.setattr(verify_sources, "page_text", lambda url: (None, "unreadable (timeout)"))
    assert verify_sources.classify("https://example/down", ["Rs 1"])["status"] == "unreadable"


def test_every_cited_page_is_collected_with_its_own_figures():
    pages = verify_sources.cited_pages()
    assert pages
    assert all(url.startswith("http") for url in pages)
    assert any("train-fare" in url for url in pages), "per-figure fare pages are not being verified"


def test_a_line_with_no_published_figure_is_reported_unpriced_not_passed():
    unpriced = verify_sources.unpriced_lines()
    assert any(line["destination"] == "shimla" and line["section"] == "transport" for line in unpriced)
    assert all(line["status"] == "unpriced" for line in unpriced)
    assert all(line["reason"] for line in unpriced)
