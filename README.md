# Telegram Football Live Scores Bot

A Python Telegram bot for Sportmonks football live scores, goals, match events, venues, periods, and league details.

## Features

- `/live` shows all live matches from Sportmonks.
- `/match <fixture_id>` shows one match with the latest event timeline.
- `/subscribe` enables live event notifications for the current chat.
- `/unsubscribe` disables live notifications.
- Uses the Sportmonks endpoint:
  `https://api.sportmonks.com/v3/football/livescores?includes=participants;scores;venue;periods;events;league`

## Setup

1. Create a Telegram bot with BotFather and copy the bot token.
2. Copy `.env.example` to `.env`.
3. Fill in:
   - `TELEGRAM_BOT_TOKEN`
   - `SPORTMONKS_API_TOKEN`
4. Install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

5. Run the bot:

```powershell
python main.py
```

## Notes

- Sportmonks credentials are loaded from `.env`; do not commit real tokens.
- Subscribed Telegram chat IDs and already-sent event IDs are stored in `data/subscribers.json`.
- The default polling interval is 45 seconds. Change `POLL_INTERVAL_SECONDS` in `.env` if needed.

## Deploying

Set these environment variables in your hosting platform:

```text
TELEGRAM_BOT_TOKEN=your-telegram-token
SPORTMONKS_API_TOKEN=your-sportmonks-token
POLL_INTERVAL_SECONDS=45
```

Use this start command:

```text
python main.py
```

The included `Procfile` uses the same command. If the platform sets a `PORT`
environment variable, the bot also starts a small health endpoint on `/health`.
