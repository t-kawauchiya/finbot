"""Tests for news deduplication and selection."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from providers.news.google_news_rss import NewsItem
from core.select_news import select_news, _normalize_title


def _item(title: str, url: str, source: str = "Src", pub: str = "") -> NewsItem:
    return NewsItem(title=title, url=url, source_name=source, published_at=pub)


class TestNormalizeTitle:
    def test_basic(self):
        assert _normalize_title("Hello, World!") == "hello world"

    def test_unicode(self):
        assert _normalize_title("ＡＢＣ") == "abc"

    def test_whitespace(self):
        assert _normalize_title("  foo   bar  ") == "foo bar"


class TestDeduplication:
    def test_same_url(self):
        items = [
            _item("News A", "https://example.com/1", "S1"),
            _item("News B", "https://example.com/1", "S2"),
        ]
        result = select_news(items, count_min=1, count_max=5)
        assert len(result) == 1
        assert result[0].title == "News A"

    def test_same_normalized_title(self):
        items = [
            _item("Big Market Rally!", "https://a.com/1", "S1"),
            _item("Big Market Rally", "https://b.com/2", "S2"),
        ]
        result = select_news(items, count_min=1, count_max=5)
        assert len(result) == 1

    def test_different_titles_kept(self):
        items = [
            _item("Stocks Rise", "https://a.com/1", "S1"),
            _item("Oil Drops", "https://b.com/2", "S2"),
        ]
        result = select_news(items, count_min=1, count_max=5)
        assert len(result) == 2


class TestSourceCap:
    def test_cap_limits_source(self):
        items = [
            _item("A1", "https://a.com/1", "Reuters", "Mon, 01 Jan 2026 10:00:00 GMT"),
            _item("A2", "https://a.com/2", "Reuters", "Mon, 01 Jan 2026 09:00:00 GMT"),
            _item("A3", "https://a.com/3", "Reuters", "Mon, 01 Jan 2026 08:00:00 GMT"),
            _item("B1", "https://b.com/1", "Bloomberg", "Mon, 01 Jan 2026 07:00:00 GMT"),
        ]
        result = select_news(items, count_min=3, count_max=5, source_cap=2)
        sources = [r.source_name for r in result]
        assert sources.count("Reuters") <= 2
        assert "Bloomberg" in sources


class TestMinCount:
    def test_fills_from_overflow_when_under_min(self):
        # 3 items from same source, source_cap=1 would give only 1
        # but count_min=3 should fill from overflow
        items = [
            _item("X1", "https://x.com/1", "Only", "Mon, 01 Jan 2026 10:00:00 GMT"),
            _item("X2", "https://x.com/2", "Only", "Mon, 01 Jan 2026 09:00:00 GMT"),
            _item("X3", "https://x.com/3", "Only", "Mon, 01 Jan 2026 08:00:00 GMT"),
        ]
        result = select_news(items, count_min=3, count_max=5, source_cap=1)
        assert len(result) == 3


class TestEmptyInput:
    def test_missing_title(self):
        items = [_item("", "https://a.com/1", "S1")]
        result = select_news(items, count_min=1, count_max=5)
        assert len(result) == 0

    def test_missing_url(self):
        items = [_item("Title", "", "S1")]
        result = select_news(items, count_min=1, count_max=5)
        assert len(result) == 0

    def test_empty_candidates(self):
        result = select_news([], count_min=3, count_max=5)
        assert len(result) == 0
