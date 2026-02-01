"""News selection: dedup, freshness sort, source-bias reduction."""

from __future__ import annotations

import logging
import re
import unicodedata
from email.utils import parsedate_to_datetime

from providers.news.google_news_rss import NewsItem

logger = logging.getLogger(__name__)


def _normalize_title(title: str) -> str:
    """Lowercase, strip punctuation/whitespace, normalize unicode."""
    t = unicodedata.normalize("NFKC", title.lower())
    t = re.sub(r"[^\w\s]", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def _parse_pub_date(item: NewsItem) -> float:
    """Return a timestamp for sorting (0.0 if unparseable)."""
    if not item.published_at:
        return 0.0
    try:
        return parsedate_to_datetime(item.published_at).timestamp()
    except Exception:
        return 0.0


def select_news(
    candidates: list[NewsItem],
    *,
    count_min: int = 3,
    count_max: int = 5,
    source_cap: int = 2,
) -> list[NewsItem]:
    """Select top news items from candidates.

    Rules (in priority order):
    1. Filter out items missing title or url
    2. Deduplicate by URL and normalized title
    3. Sort by freshness (newest first)
    4. Cap same-source items to `source_cap`
    5. Take up to `count_max`
    6. If fewer than `count_min`, relax source cap
    """
    # 1. Filter
    valid = [n for n in candidates if n.title and n.url]

    # 2. Deduplicate
    seen_urls: set[str] = set()
    seen_titles: set[str] = set()
    deduped: list[NewsItem] = []
    for item in valid:
        url = item.url.strip()
        norm_title = _normalize_title(item.title)
        if url in seen_urls or norm_title in seen_titles:
            continue
        seen_urls.add(url)
        seen_titles.add(norm_title)
        deduped.append(item)

    # 3. Sort by freshness
    deduped.sort(key=_parse_pub_date, reverse=True)

    # 4. Source-cap pass
    source_counts: dict[str, int] = {}
    capped: list[NewsItem] = []
    overflow: list[NewsItem] = []
    for item in deduped:
        src = item.source_name or "unknown"
        cnt = source_counts.get(src, 0)
        if cnt < source_cap:
            capped.append(item)
            source_counts[src] = cnt + 1
        else:
            overflow.append(item)

    # 5. Take up to count_max
    result = capped[:count_max]

    # 6. If under count_min, fill from overflow
    if len(result) < count_min:
        for item in overflow:
            if len(result) >= count_max:
                break
            result.append(item)

    logger.info("News selection: %d candidates -> %d selected", len(candidates), len(result))
    return result
