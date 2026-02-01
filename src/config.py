"""Configuration loaded from environment variables."""

import os
import logging

import boto3

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Stooq symbol mapping (TBD items left empty – treated as missing)
# ---------------------------------------------------------------------------
STOOQ_SYMBOLS: dict[str, str] = {
    "SP500": "^spx",
    "NIKKEI": "",       # TBD
    "STOXX600": "",     # TBD
    "USDJPY": "usdjpy",
    "JP10Y": "10yjpy.b",
    "WTI": "",          # TBD
    "GOLD": "",         # TBD
    "BTC": "",          # TBD
}

# FRED series mapping
FRED_SERIES: dict[str, str] = {
    "US2Y": "DGS2",
    "US10Y": "DGS10",
    "VIX": "VIXCLS",
}

# Google News RSS feeds
NEWS_FEEDS: list[dict[str, str]] = [
    {
        "name": "US Business",
        "url": "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=en-US&gl=US&ceid=US:en",
    },
    {
        "name": "JP Business",
        "url": "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=ja&gl=JP&ceid=JP:ja",
    },
]

# ---------------------------------------------------------------------------
# Environment helpers
# ---------------------------------------------------------------------------

def _env(key: str, default: str = "") -> str:
    return os.environ.get(key, default)


def _env_int(key: str, default: int) -> int:
    v = os.environ.get(key)
    if v is None:
        return default
    try:
        return int(v)
    except ValueError:
        return default


def _env_float(key: str, default: float) -> float:
    v = os.environ.get(key)
    if v is None:
        return default
    try:
        return float(v)
    except ValueError:
        return default


# ---------------------------------------------------------------------------
# Secrets from Parameter Store
# ---------------------------------------------------------------------------
_ssm_client = None


def _ssm():
    global _ssm_client
    if _ssm_client is None:
        _ssm_client = boto3.client("ssm")
    return _ssm_client


def get_secret(param_name: str) -> str:
    """Fetch a SecureString value from SSM Parameter Store."""
    resp = _ssm().get_parameter(Name=param_name, WithDecryption=True)
    return resp["Parameter"]["Value"]


# ---------------------------------------------------------------------------
# Public config accessors
# ---------------------------------------------------------------------------

class Config:
    """Immutable-ish runtime configuration."""

    def __init__(self) -> None:
        # Parameter Store paths
        self.discord_webhook_param = _env("DISCORD_WEBHOOK_PARAM", "/finbot/DISCORD_WEBHOOK_URL")
        self.openai_key_param = _env("OPENAI_KEY_PARAM", "/finbot/OPENAI_API_KEY")
        self.fred_api_key_param = _env("FRED_API_KEY_PARAM", "/finbot/FRED_API_KEY")

        # News
        self.news_count_min = _env_int("NEWS_COUNT_MIN", 3)
        self.news_count_max = _env_int("NEWS_COUNT_MAX", 5)
        self.news_candidate_limit = _env_int("NEWS_CANDIDATE_LIMIT_PER_FEED", 20)
        self.news_source_cap = _env_int("NEWS_SOURCE_CAP_IN_TOP5", 2)

        # LLM
        self.llm_primary_model = _env("LLM_PRIMARY_MODEL", "gpt-5-mini")
        self.llm_fallback_model = _env("LLM_FALLBACK_MODEL", "gpt-5.2")
        self.llm_temperature = _env_float("LLM_TEMPERATURE", 0.2)

        # S3
        self.archive_to_s3 = _env("ARCHIVE_TO_S3", "true").lower() == "true"
        self.s3_bucket = _env("S3_BUCKET_NAME", "")
        self.s3_prefix = _env("S3_PREFIX", "runs/")

        # Resolved secrets (populated lazily)
        self._discord_webhook_url: str | None = None
        self._openai_api_key: str | None = None
        self._fred_api_key: str | None = None

    # --- lazy secret resolution ---
    @property
    def discord_webhook_url(self) -> str:
        if self._discord_webhook_url is None:
            env_val = os.environ.get("DISCORD_WEBHOOK_URL")
            if env_val:
                self._discord_webhook_url = env_val
            else:
                self._discord_webhook_url = get_secret(self.discord_webhook_param)
        return self._discord_webhook_url

    @property
    def openai_api_key(self) -> str:
        if self._openai_api_key is None:
            env_val = os.environ.get("OPENAI_API_KEY")
            if env_val:
                self._openai_api_key = env_val
            else:
                self._openai_api_key = get_secret(self.openai_key_param)
        return self._openai_api_key

    @property
    def fred_api_key(self) -> str:
        if self._fred_api_key is None:
            env_val = os.environ.get("FRED_API_KEY")
            if env_val:
                self._fred_api_key = env_val
            else:
                try:
                    self._fred_api_key = get_secret(self.fred_api_key_param)
                except Exception:
                    self._fred_api_key = ""
        return self._fred_api_key
