"""Tests for Discord formatting: disclaimer, character limits."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from providers.market.stooq import MarketData
from providers.news.google_news_rss import NewsItem
from core.format_discord import (
    ensure_disclaimer,
    truncate_if_needed,
    build_fallback_post,
    format_snapshot_lines,
    MAX_DISCORD_LENGTH,
    DISCLAIMER,
)


class TestEnsureDisclaimer:
    def test_adds_when_missing(self):
        text = "Some market summary here."
        result = ensure_disclaimer(text)
        assert DISCLAIMER in result

    def test_keeps_existing(self):
        text = f"Summary.\n\n{DISCLAIMER}"
        result = ensure_disclaimer(text)
        assert result.count("not financial advice") == 1

    def test_case_insensitive_check(self):
        text = "Summary.\n\n*This is NOT financial advice.*"
        result = ensure_disclaimer(text)
        # Should not double-add
        assert result.count("financial advice") == 1


class TestTruncate:
    def test_short_text_unchanged(self):
        text = "Short text."
        assert truncate_if_needed(text) == text

    def test_long_text_truncated(self):
        text = "A" * 2500
        result = truncate_if_needed(text)
        assert len(result) <= MAX_DISCORD_LENGTH
        assert DISCLAIMER in result

    def test_exactly_at_limit(self):
        text = "B" * MAX_DISCORD_LENGTH
        result = truncate_if_needed(text)
        assert len(result) <= MAX_DISCORD_LENGTH


class TestFallbackPost:
    def _snapshot(self) -> dict[str, MarketData | None]:
        return {
            "SP500": MarketData("S&P 500", 5100.0, 50.0, 1.0, "2026-01-31"),
            "NIKKEI": None,
            "STOXX600": None,
            "USDJPY": MarketData("USDJPY", 149.50, 0.5, 0.34, "2026-01-31"),
            "US2Y": None,
            "US10Y": None,
            "US10Y2Y_SPREAD": None,
            "JP10Y": None,
            "VIX": None,
            "WTI": None,
            "GOLD": None,
            "BTC": None,
        }

    def test_contains_disclaimer(self):
        news = [NewsItem("Test headline", "https://example.com", "Src", "")]
        text = build_fallback_post("2026-01-31", self._snapshot(), news)
        assert "not financial advice" in text.lower()

    def test_under_discord_limit(self):
        news = [NewsItem(f"News {i}", f"https://example.com/{i}", "Src", "") for i in range(5)]
        text = build_fallback_post("2026-01-31", self._snapshot(), news)
        assert len(text) <= MAX_DISCORD_LENGTH

    def test_contains_header(self):
        text = build_fallback_post("2026-01-31", self._snapshot(), [])
        assert "Daily Market Digest" in text
        assert "2026-01-31" in text

    def test_contains_available_data(self):
        text = build_fallback_post("2026-01-31", self._snapshot(), [])
        assert "S&P 500" in text
        assert "N/A" in text  # missing data
