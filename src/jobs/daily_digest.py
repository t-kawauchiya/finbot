"""Main job: daily market digest pipeline."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone, timedelta

from config import Config, STOOQ_SYMBOLS, FRED_SERIES, NEWS_FEEDS
from providers.market.stooq import MarketData, fetch_stooq
from providers.market.fred import fetch_fred
from providers.news.google_news_rss import NewsItem, fetch_google_news
from core.select_news import select_news
from core.compose_prompt import compose_prompt
from core.summarize import summarize
from core.format_discord import (
    build_fallback_post,
    ensure_disclaimer,
    post_to_discord,
)
from core.archive import build_archive, save_to_s3

logger = logging.getLogger(__name__)
JST = timezone(timedelta(hours=9))


def _compute_spread(
    us10y: MarketData | None, us2y: MarketData | None
) -> MarketData | None:
    """Compute 10Y-2Y spread in basis points."""
    if us10y is None or us2y is None:
        return None
    if us10y.value is None or us2y.value is None:
        return None

    spread_val = round((us10y.value - us2y.value) * 100, 1)  # bp

    spread_chg: float | None = None
    if us10y.change_abs is not None and us2y.change_abs is not None:
        prev_spread = (us10y.value - us10y.change_abs) - (us2y.value - us2y.change_abs)
        cur_spread = us10y.value - us2y.value
        spread_chg = round((cur_spread - prev_spread) * 100, 1)  # bp

    return MarketData(
        label="US 10Y-2Y Spread",
        value=spread_val,
        change_abs=spread_chg,
        change_pct=None,
        as_of=us10y.as_of,
        unit="bp",
    )


def run_daily_digest(cfg: Config) -> dict:
    """Execute the full daily digest pipeline.

    Returns the RunArchive dict.
    """
    run_id = str(uuid.uuid4())
    started_at = datetime.now(timezone.utc).isoformat()
    now_jst = datetime.now(JST)
    run_date_jst = now_jst.strftime("%Y-%m-%d")
    errors: list[dict[str, str]] = []
    status = "success"

    logger.info("=== Daily Digest START run_id=%s date=%s ===", run_id, run_date_jst)

    # ---------------------------------------------------------------
    # 1. Market data
    # ---------------------------------------------------------------
    snapshot: dict[str, MarketData | None] = {}

    # Stooq
    for key, symbol in STOOQ_SYMBOLS.items():
        unit = "%" if "10Y" in key else ""
        md = fetch_stooq(symbol, key, unit=unit)
        if md is None and symbol:
            errors.append({"step": "market_stooq", "message": f"{key} fetch failed"})
            status = "partial"
        elif not symbol:
            status = "partial"  # TBD symbol
        snapshot[key] = md

    # FRED (overwrites Stooq for these keys)
    fred_key = cfg.fred_api_key
    for key, series_id in FRED_SERIES.items():
        unit = "%" if key != "VIX" else ""
        md = fetch_fred(series_id, key, fred_key, unit=unit)
        if md is None:
            errors.append({"step": "market_fred", "message": f"{key} fetch failed"})
            if snapshot.get(key) is None:
                status = "partial"
        else:
            snapshot[key] = md

    # Computed: 10Y-2Y spread
    snapshot["US10Y2Y_SPREAD"] = _compute_spread(
        snapshot.get("US10Y"), snapshot.get("US2Y")
    )

    missing_keys = [k for k, v in snapshot.items() if v is None]
    if missing_keys:
        logger.warning("Missing market data: %s", missing_keys)

    # ---------------------------------------------------------------
    # 2. News
    # ---------------------------------------------------------------
    all_candidates: list[NewsItem] = []
    for feed in NEWS_FEEDS:
        try:
            items = fetch_google_news(feed["url"], limit=cfg.news_candidate_limit)
            all_candidates.extend(items)
        except Exception as exc:
            errors.append({"step": "news_fetch", "message": f"{feed['name']}: {exc}"})
            status = "partial"

    news = select_news(
        all_candidates,
        count_min=cfg.news_count_min,
        count_max=cfg.news_count_max,
        source_cap=cfg.news_source_cap,
    )
    if len(news) < cfg.news_count_min:
        errors.append({"step": "news_select", "message": f"only {len(news)} news items"})
        status = "partial"

    # ---------------------------------------------------------------
    # 3. LLM summary
    # ---------------------------------------------------------------
    discord_text = ""
    try:
        user_prompt = compose_prompt(run_date_jst, snapshot, news)
        text, model_used, llm_errors = summarize(
            api_key=cfg.openai_api_key,
            user_prompt=user_prompt,
            primary_model=cfg.llm_primary_model,
            fallback_model=cfg.llm_fallback_model,
            temperature=cfg.llm_temperature,
            news_count_min=cfg.news_count_min,
            news_count_max=cfg.news_count_max,
        )
        for e in llm_errors:
            errors.append({"step": "summarize", "message": e})

        if text:
            discord_text = ensure_disclaimer(text)
            if llm_errors:
                status = "partial"
        else:
            # Full LLM failure -> fallback post
            logger.warning("LLM failed entirely, using fallback template")
            discord_text = build_fallback_post(run_date_jst, snapshot, news)
            status = "partial"
    except Exception as exc:
        logger.error("Summarization error: %s", exc)
        errors.append({"step": "summarize", "message": str(exc)})
        discord_text = build_fallback_post(run_date_jst, snapshot, news)
        status = "partial"

    # ---------------------------------------------------------------
    # 4. Post to Discord
    # ---------------------------------------------------------------
    try:
        post_to_discord(cfg.discord_webhook_url, discord_text)
    except Exception as exc:
        logger.error("Discord post failed: %s", exc)
        errors.append({"step": "discord_post", "message": str(exc)})
        status = "failed"

    # ---------------------------------------------------------------
    # 5. Archive to S3
    # ---------------------------------------------------------------
    archive = build_archive(
        run_id=run_id,
        run_date_jst=run_date_jst,
        started_at=started_at,
        status=status,
        snapshot=snapshot,
        news=news,
        discord_text=discord_text,
        errors=errors,
    )

    if cfg.archive_to_s3 and cfg.s3_bucket:
        try:
            save_to_s3(archive, cfg.s3_bucket, cfg.s3_prefix, run_date_jst, run_id)
        except Exception as exc:
            logger.error("S3 archive failed: %s", exc)
            errors.append({"step": "s3_archive", "message": str(exc)})
            # Don't change status to failed if Discord succeeded

    logger.info("=== Daily Digest END run_id=%s status=%s errors=%d ===",
                run_id, status, len(errors))
    return archive
