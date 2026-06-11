from __future__ import annotations

import logging

from football_bot.config import load_settings
from football_bot.health import start_health_server_from_env
from football_bot.telegram_app import FootballBot


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    start_health_server_from_env()
    settings = load_settings()
    FootballBot(settings).run()


if __name__ == "__main__":
    main()
