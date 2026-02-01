"""Discord message formatting and posting."""

from __future__ import annotations

import logging

from core.http import post as http_post
from providers.market.stooq import MarketData
from providers.news.google_news_rss import NewsItem

logger = logging.getLogger(__name__)

MAX_DISCORD_LENGTH = 2000  # Discord message limit
TARGET_LENGTH = 1500
DISCLAIMER = "*This is not financial advice.*"


def _fmt_chg_pct(md: MarketData | None) -> str:
    if md is None or md.change_pct is None:
        return "N/A"
    return f"{md.change_pct:+.2f}%"


def _fmt_bp(md: MarketData | None) -> str:
    if md is None or md.change_abs is None:
        return "N/A"
    bp = md.change_abs * 100  # yield change in decimal -> bp
    return f"{bp:+.1f}bp"


def _fmt_bp_direct(md: MarketData | None) -> str:
    """For data already in percentage points (FRED yields)."""
    if md is None or md.change_abs is None:
        return "N/A"
    bp = md.change_abs * 100
    return f"{bp:+.1f}bp"


def _fmt_val(md: MarketData | None, decimals: int = 2) -> str:
    if md is None or md.value is None:
        return "N/A"
    return f"{md.value:,.{decimals}f}"


def format_snapshot_lines(snapshot: dict[str, MarketData | None]) -> str:
    """Format the Market Snapshot section."""
    sp = snapshot.get("SP500")
    nk = snapshot.get("NIKKEI")
    sx = snapshot.get("STOXX600")
    fx = snapshot.get("USDJPY")
    us2 = snapshot.get("US2Y")
    us10 = snapshot.get("US10Y")
    spread = snapshot.get("US10Y2Y_SPREAD")
    jp10 = snapshot.get("JP10Y")
    vix = snapshot.get("VIX")
    wti = snapshot.get("WTI")
    gold = snapshot.get("GOLD")
    btc = snapshot.get("BTC")

    def _yield_bp(md: MarketData | None) -> str:
        if md is None or md.change_abs is None:
            return "N/A"
        return f"{md.change_abs * 100:+.1f}bp"

    lines = [
        f"- US: S&P 500 {_fmt_val(sp, 0)} ({_fmt_chg_pct(sp)})",
        f"- JP: Nikkei 225 {_fmt_val(nk, 0)} ({_fmt_chg_pct(nk)})",
        f"- EU: STOXX 600 {_fmt_val(sx)} ({_fmt_chg_pct(sx)})",
        f"- FX: USDJPY {_fmt_val(fx)} ({_fmt_chg_pct(fx)})",
    ]

    # Rates line
    us2_str = f"{_fmt_val(us2)}% ({_yield_bp(us2)})" if us2 else "N/A"
    us10_str = f"{_fmt_val(us10)}% ({_yield_bp(us10)})" if us10 else "N/A"
    spread_str = "N/A"
    spread_chg = "N/A"
    if spread and spread.value is not None:
        spread_str = f"{spread.value:+.0f}bp"
        if spread.change_abs is not None:
            spread_chg = f"{spread.change_abs:+.0f}bp"
    lines.append(f"- Rates: US2Y {us2_str} / US10Y {us10_str} / 10-2 {spread_str} ({spread_chg})")

    lines.append(f"- JP10Y: {_fmt_val(jp10)}% ({_yield_bp(jp10)})")
    lines.append(f"- VIX: {_fmt_val(vix)} ({_fmt_chg_pct(vix)})")
    lines.append(f"- WTI: {_fmt_val(wti)} ({_fmt_chg_pct(wti)}) / Gold: {_fmt_val(gold)} ({_fmt_chg_pct(gold)})")
    lines.append(f"- BTC: {_fmt_val(btc, 0)} ({_fmt_chg_pct(btc)})")

    return "\n".join(lines)


def build_fallback_post(
    run_date_jst: str,
    snapshot: dict[str, MarketData | None],
    news: list[NewsItem],
) -> str:
    """Build a facts-only fallback post when LLM fails."""
    parts: list[str] = []
    parts.append(f"**Daily Market Digest — {run_date_jst}（前日まとめ）**")
    parts.append("")
    parts.append("**Market Snapshot**")
    parts.append(format_snapshot_lines(snapshot))
    parts.append("")

    if news:
        parts.append(f"**Top News（{len(news)}）**")
        for item in news:
            src = f"（{item.source_name}）" if item.source_name else ""
            parts.append(f"- {item.title}{src} {item.url}")
        parts.append("")

    parts.append(DISCLAIMER)
    text = "\n".join(parts)

    # Truncate if over Discord limit
    if len(text) > MAX_DISCORD_LENGTH:
        text = text[: MAX_DISCORD_LENGTH - 50] + "\n...\n" + DISCLAIMER

    return text


def ensure_disclaimer(text: str) -> str:
    """Ensure the disclaimer is present at the end."""
    if "not financial advice" not in text.lower():
        text = text.rstrip() + "\n\n" + DISCLAIMER
    return text


def truncate_if_needed(text: str) -> str:
    """Truncate to Discord limit if needed."""
    if len(text) <= MAX_DISCORD_LENGTH:
        return text
    return text[: MAX_DISCORD_LENGTH - 50] + "\n...\n" + DISCLAIMER


def post_to_discord(webhook_url: str, text: str) -> None:
    """Post message to Discord webhook with retry."""
    text = ensure_disclaimer(text)
    text = truncate_if_needed(text)
    http_post(webhook_url, json={"content": text})
    logger.info("Discord post success (%d chars)", len(text))
