"""HTTP utility with retry + exponential back-off + jitter."""

import logging
import random
import time

import requests

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 15  # seconds
MAX_RETRIES = 3
BACKOFF_BASE = 1.0  # seconds


def get(url: str, *, timeout: int = DEFAULT_TIMEOUT, params: dict | None = None,
        headers: dict | None = None, max_retries: int = MAX_RETRIES) -> requests.Response:
    """GET with exponential back-off (base * 2^n + jitter)."""
    last_exc: Exception | None = None
    for attempt in range(max_retries):
        try:
            resp = requests.get(url, timeout=timeout, params=params, headers=headers)
            resp.raise_for_status()
            return resp
        except requests.RequestException as exc:
            last_exc = exc
            if attempt < max_retries - 1:
                wait = BACKOFF_BASE * (2 ** attempt) + random.uniform(0, 0.5)
                logger.warning("GET %s attempt %d failed (%s), retrying in %.1fs", url, attempt + 1, exc, wait)
                time.sleep(wait)
    raise last_exc  # type: ignore[misc]


def post(url: str, *, json: dict | None = None, timeout: int = DEFAULT_TIMEOUT,
         headers: dict | None = None, max_retries: int = MAX_RETRIES) -> requests.Response:
    """POST with exponential back-off."""
    last_exc: Exception | None = None
    for attempt in range(max_retries):
        try:
            resp = requests.post(url, json=json, timeout=timeout, headers=headers)
            resp.raise_for_status()
            return resp
        except requests.RequestException as exc:
            last_exc = exc
            if attempt < max_retries - 1:
                wait = BACKOFF_BASE * (2 ** attempt) + random.uniform(0, 0.5)
                logger.warning("POST %s attempt %d failed (%s), retrying in %.1fs", url, attempt + 1, exc, wait)
                time.sleep(wait)
    raise last_exc  # type: ignore[misc]
