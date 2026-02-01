"""Compose the LLM prompt from market data + news."""

from __future__ import annotations

from providers.market.stooq import MarketData
from providers.news.google_news_rss import NewsItem

SYSTEM_PROMPT = """\
You are a concise financial analyst writing a daily digest for Discord.
Write in the EXACT template format below. Do NOT add extra sections.
Rules:
- Total length must be under 1500 characters.
- Use fixed vocabulary for Market Tone: risk-on/neutral/risk-off (Risk sentiment), \
policy-expectations-led/long-end-led/curve-steepening/curve-flattening/mixed (Rates), \
yen-weakening/yen-strengthening/range (FX), \
inflation-upside/inflation-downside/geopolitics-risk/mixed (Commodities), \
risk-on-bid/risk-off-pressure/mixed (Crypto).
- "What moved the market?" items must end with (ref: News N) referencing Top News number.
- Keep hypothesis non-assertive ("may", "likely", "possible factor").
- End with: *This is not financial advice.*
- Write in English.
"""


def compose_prompt(
    run_date_jst: str,
    snapshot: dict[str, MarketData | None],
    news: list[NewsItem],
) -> str:
    """Build the user prompt including data context."""

    lines: list[str] = []
    lines.append(f"Date: {run_date_jst}")
    lines.append("")

    # --- Market data context ---
    lines.append("=== Market Data ===")
    for key, md in snapshot.items():
        if md is None or md.value is None:
            lines.append(f"- {key}: MISSING")
            continue
        chg = ""
        if md.change_abs is not None:
            if md.unit == "%" or md.unit == "bp":
                chg = f" chg: {md.change_abs:+.2f}{md.unit}"
            else:
                chg = f" chg: {md.change_abs:+.2f}"
        pct = ""
        if md.change_pct is not None:
            pct = f" ({md.change_pct:+.2f}%)"
        lines.append(f"- {md.label}: {md.value}{chg}{pct} [as_of: {md.as_of}]")

    lines.append("")

    # --- News context ---
    lines.append("=== Top News (numbered) ===")
    for i, item in enumerate(news, 1):
        src = f" ({item.source_name})" if item.source_name else ""
        lines.append(f"News {i}: {item.title}{src}")
        lines.append(f"  URL: {item.url}")

    lines.append("")
    lines.append("=== Instructions ===")
    lines.append(
        "Generate the Discord post using EXACTLY this template structure:\n"
        "1. **Daily Market Digest — {date}（前日まとめ）**\n"
        "2. **Market Snapshot** (bullet list of all available indicators)\n"
        "3. **Market Tone（定性 / 3〜6行）** (use fixed vocabulary)\n"
        "4. **What moved the market?（最大3）** (1-3 items, each ending with (ref: News N))\n"
        "5. **Top News（N）** (list with title, source, URL)\n"
        "6. **Context** (1-3 bullet background context)\n"
        "7. *This is not financial advice.*\n\n"
        "Mark missing indicators with 'N/A'. Keep total under 1500 chars."
    )

    return "\n".join(lines)


TEMPLATE_FORMAT = """\
**Daily Market Digest — {run_date_jst}（前日まとめ）**

**Market Snapshot**
{snapshot_text}

**Market Tone（定性 / 3〜6行）**
{tone_text}

**What moved the market?（最大3）**
{movers_text}

**Top News（{news_count}）**
{news_text}

**Context**
{context_text}

*This is not financial advice.*"""
