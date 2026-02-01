"""OpenAI LLM summarization with primary/fallback routing."""

from __future__ import annotations

import logging

import requests as _requests

from core.compose_prompt import SYSTEM_PROMPT

logger = logging.getLogger(__name__)

OPENAI_CHAT_URL = "https://api.openai.com/v1/chat/completions"
DISCLAIMER = "*This is not financial advice.*"


def _call_openai(
    api_key: str,
    model: str,
    user_prompt: str,
    temperature: float,
) -> str:
    """Call OpenAI Chat Completions API and return the text."""
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "temperature": temperature,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": 2000,
    }
    resp = _requests.post(OPENAI_CHAT_URL, json=payload, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"].strip()


def _validate_output(text: str, news_count_min: int, news_count_max: int) -> list[str]:
    """Simple output validation. Returns list of failure reasons (empty = pass)."""
    failures: list[str] = []

    # Character count
    if len(text) > 1500:
        failures.append(f"too_long ({len(text)} chars)")

    # Disclaimer present
    if "not financial advice" not in text.lower():
        failures.append("missing_disclaimer")

    # Count Top News items (lines starting with "- " under Top News)
    in_news = False
    news_count = 0
    for line in text.split("\n"):
        stripped = line.strip()
        if "Top News" in stripped:
            in_news = True
            continue
        if in_news:
            if stripped.startswith("- "):
                news_count += 1
            elif stripped.startswith("**") or stripped == "":
                if news_count > 0:
                    in_news = False

    if news_count < news_count_min:
        failures.append(f"too_few_news ({news_count})")
    if news_count > news_count_max:
        failures.append(f"too_many_news ({news_count})")

    # Count "What moved" items
    in_movers = False
    mover_count = 0
    for line in text.split("\n"):
        stripped = line.strip()
        if "What moved" in stripped:
            in_movers = True
            continue
        if in_movers:
            if stripped and stripped[0].isdigit() and ")" in stripped[:3]:
                mover_count += 1
            elif stripped.startswith("**") or stripped == "":
                if mover_count > 0:
                    in_movers = False

    if mover_count > 3:
        failures.append(f"too_many_movers ({mover_count})")

    return failures


def summarize(
    api_key: str,
    user_prompt: str,
    *,
    primary_model: str = "gpt-5-mini",
    fallback_model: str = "gpt-5.2",
    temperature: float = 0.2,
    news_count_min: int = 3,
    news_count_max: int = 5,
) -> tuple[str, str, list[str]]:
    """Generate summary, returning (text, model_used, errors).

    Routing:
    1. Try primary model
    2. If validation fails, try fallback
    3. If fallback also fails, return fallback text anyway (partial)
    """
    errors: list[str] = []

    # Primary
    try:
        text = _call_openai(api_key, primary_model, user_prompt, temperature)
        failures = _validate_output(text, news_count_min, news_count_max)
        if not failures:
            return text, primary_model, []
        logger.warning("Primary model validation failed: %s", failures)
        errors.append(f"primary_validation: {failures}")
    except Exception as exc:
        logger.error("Primary model call failed: %s", exc)
        errors.append(f"primary_call: {exc}")
        text = ""

    # Fallback
    try:
        text = _call_openai(api_key, fallback_model, user_prompt, temperature)
        failures = _validate_output(text, news_count_min, news_count_max)
        if not failures:
            return text, fallback_model, errors
        logger.warning("Fallback model validation also failed: %s", failures)
        errors.append(f"fallback_validation: {failures}")
        # Return fallback text anyway (partial)
        return text, fallback_model, errors
    except Exception as exc:
        logger.error("Fallback model call failed: %s", exc)
        errors.append(f"fallback_call: {exc}")

    return "", "", errors
