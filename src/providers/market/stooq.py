"""Stooq CSV daily data provider."""

from __future__ import annotations

import csv
import io
import logging
from dataclasses import dataclass
from datetime import datetime

from core.http import get as http_get

logger = logging.getLogger(__name__)

STOOQ_URL = "https://stooq.com/q/d/l/"


@dataclass
class MarketData:
    label: str
    value: float | None
    change_abs: float | None
    change_pct: float | None
    as_of: str  # ISO-8601 date
    unit: str = ""  # "%" for yields, "bp" for spread, "" otherwise


def fetch_stooq(symbol: str, label: str, *, unit: str = "") -> MarketData | None:
    """Fetch last 2 trading days from Stooq CSV and compute change.

    Returns None if the symbol is empty or data cannot be fetched.
    """
    if not symbol:
        return None

    try:
        resp = http_get(STOOQ_URL, params={"s": symbol, "i": "d"})
        text = resp.text.strip()
        if not text or "No data" in text:
            logger.warning("Stooq: no data for %s", symbol)
            return None

        reader = csv.DictReader(io.StringIO(text))
        rows = []
        for row in reader:
            try:
                rows.append({
                    "date": row["Date"],
                    "close": float(row["Close"]),
                })
            except (KeyError, ValueError):
                continue

        if not rows:
            return None

        # Sort by date descending
        rows.sort(key=lambda r: r["date"], reverse=True)

        latest = rows[0]
        value = latest["close"]
        as_of = latest["date"]

        change_abs: float | None = None
        change_pct: float | None = None

        if len(rows) >= 2:
            prev = rows[1]["close"]
            change_abs = round(value - prev, 4)
            if prev != 0:
                change_pct = round((value - prev) / prev * 100, 2)

        return MarketData(
            label=label,
            value=value,
            change_abs=change_abs,
            change_pct=change_pct,
            as_of=as_of,
            unit=unit,
        )
    except Exception as exc:
        logger.error("Stooq fetch failed for %s (%s): %s", label, symbol, exc)
        return None
