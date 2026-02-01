"""FRED API data provider (US2Y, US10Y, VIX)."""

from __future__ import annotations

import logging

from core.http import get as http_get
from providers.market.stooq import MarketData

logger = logging.getLogger(__name__)

FRED_BASE = "https://api.stlouisfed.org/fred/series/observations"


def fetch_fred(series_id: str, label: str, api_key: str, *, unit: str = "%") -> MarketData | None:
    """Fetch the last 2 observations from FRED and compute change."""
    if not api_key:
        logger.warning("FRED: no API key, skipping %s", label)
        return None

    try:
        params = {
            "series_id": series_id,
            "api_key": api_key,
            "file_type": "json",
            "sort_order": "desc",
            "limit": "10",  # get a few extra in case of '.' (missing) values
        }
        resp = http_get(FRED_BASE, params=params)
        data = resp.json()

        observations = []
        for obs in data.get("observations", []):
            val_str = obs.get("value", ".")
            if val_str == ".":
                continue
            try:
                observations.append({
                    "date": obs["date"],
                    "value": float(val_str),
                })
            except (KeyError, ValueError):
                continue

        if not observations:
            return None

        latest = observations[0]
        value = latest["value"]
        as_of = latest["date"]

        change_abs: float | None = None
        change_pct: float | None = None

        if len(observations) >= 2:
            prev = observations[1]["value"]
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
        logger.error("FRED fetch failed for %s (%s): %s", label, series_id, exc)
        return None
