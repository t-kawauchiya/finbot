"""RunArchive generation and S3 storage."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict
from datetime import datetime, timezone

import boto3

from providers.market.stooq import MarketData
from providers.news.google_news_rss import NewsItem

logger = logging.getLogger(__name__)


def build_archive(
    run_id: str,
    run_date_jst: str,
    started_at: str,
    status: str,
    snapshot: dict[str, MarketData | None],
    news: list[NewsItem],
    discord_text: str,
    errors: list[dict[str, str]],
) -> dict:
    """Build the RunArchive dict."""
    finished_at = datetime.now(timezone.utc).isoformat()

    market_data = []
    for key, md in snapshot.items():
        if md is not None:
            market_data.append(asdict(md))
        else:
            market_data.append({"label": key, "value": None, "status": "missing"})

    news_data = [asdict(n) for n in news]

    return {
        "schema_version": 1,
        "run_id": run_id,
        "run_date_jst": run_date_jst,
        "started_at": started_at,
        "finished_at": finished_at,
        "status": status,
        "market_snapshot": market_data,
        "top_news": news_data,
        "discord_text": discord_text,
        "errors": errors,
    }


def save_to_s3(
    archive: dict,
    bucket: str,
    prefix: str,
    run_date_jst: str,
    run_id: str,
) -> None:
    """Save RunArchive JSON to S3."""
    key = f"{prefix}{run_date_jst}/{run_id}.json"
    body = json.dumps(archive, ensure_ascii=False, indent=2, default=str)

    try:
        s3 = boto3.client("s3")
        s3.put_object(
            Bucket=bucket,
            Key=key,
            Body=body.encode("utf-8"),
            ContentType="application/json",
        )
        logger.info("Archive saved to s3://%s/%s", bucket, key)
    except Exception as exc:
        logger.error("S3 save failed: %s", exc)
        raise
