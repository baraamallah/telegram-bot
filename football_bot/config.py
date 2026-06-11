from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    telegram_bot_token: str
    sportmonks_api_token: str
    sportmonks_base_url: str = "https://api.sportmonks.com/v3/football"
    poll_interval_seconds: int = 45
    subscribers_file: str = "data/subscribers.json"


def load_settings() -> Settings:
    load_dotenv()

    telegram_bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    sportmonks_api_token = os.getenv("SPORTMONKS_API_TOKEN", "").strip()

    missing = []
    if not telegram_bot_token:
        missing.append("TELEGRAM_BOT_TOKEN")
    if not sportmonks_api_token:
        missing.append("SPORTMONKS_API_TOKEN")
    if missing:
        joined = ", ".join(missing)
        raise RuntimeError(f"Missing required environment variable(s): {joined}")

    return Settings(
        telegram_bot_token=telegram_bot_token,
        sportmonks_api_token=sportmonks_api_token,
        sportmonks_base_url=os.getenv(
            "SPORTMONKS_BASE_URL", "https://api.sportmonks.com/v3/football"
        ).rstrip("/"),
        poll_interval_seconds=int(os.getenv("POLL_INTERVAL_SECONDS", "45")),
        subscribers_file=os.getenv("SUBSCRIBERS_FILE", "data/subscribers.json"),
    )
