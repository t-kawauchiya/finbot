"""Google News RSS feed provider."""

from __future__ import annotations

import logging
from dataclasses import dataclass

import feedparser

from core.http import get as http_get

logger = logging.getLogger(__name__)


@dataclass
class NewsItem:
    title: str
    url: str
    source_name: str
    published_at: str  # ISO-8601 or empty


def fetch_google_news(feed_url: str, *, limit: int = 20) -> list[NewsItem]:
    """Fetch up to `limit` news items from a Google News RSS feed."""
    try:
        resp = http_get(feed_url, timeout=10)
        feed = feedparser.parse(resp.text)
    except Exception as exc:
        logger.error("RSS fetch failed for %s: %s", feed_url, exc)
        return []

    items: list[NewsItem] = []
    for entry in feed.entries[:limit]:
        title = entry.get("title", "").strip()
        link = entry.get("link", "").strip()
        if not title or not link:
            continue

        # Google News title format: "Headline - Source"
        source_name = ""
        if " - " in title:
            parts = title.rsplit(" - ", 1)
            title = parts[0].strip()
            source_name = parts[1].strip()

        published = entry.get("published", "")

        items.append(NewsItem(
            title=title,
            url=link,
            source_name=source_name,
            published_at=published,
        ))

    logger.info("RSS: fetched %d items from %s", len(items), feed_url)
    return items
