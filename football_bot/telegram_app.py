from __future__ import annotations

import logging
from html import escape
from typing import Any

import httpx
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import Application, CommandHandler, ContextTypes

from football_bot.config import Settings
from football_bot.formatting import (
    GOAL_TYPE_ID,
    as_fixtures,
    event_fingerprint,
    format_event,
    format_fixture,
    format_livescores,
    participants_by_location,
)
from football_bot.sportmonks import SportmonksClient
from football_bot.storage import SubscriptionStore

logger = logging.getLogger(__name__)


class FootballBot:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.sportmonks = SportmonksClient(
            api_token=settings.sportmonks_api_token,
            base_url=settings.sportmonks_base_url,
        )
        self.store = SubscriptionStore(settings.subscribers_file)
        self.app = Application.builder().token(settings.telegram_bot_token).build()
        self._register_handlers()

    def run(self) -> None:
        self.app.job_queue.run_repeating(
            self._poll_live_events,
            interval=self.settings.poll_interval_seconds,
            first=10,
            name="live-event-poll",
        )
        self.app.run_polling(allowed_updates=Update.ALL_TYPES)

    def _register_handlers(self) -> None:
        self.app.add_handler(CommandHandler("start", self._start))
        self.app.add_handler(CommandHandler("help", self._help))
        self.app.add_handler(CommandHandler("live", self._live))
        self.app.add_handler(CommandHandler("match", self._match))
        self.app.add_handler(CommandHandler("subscribe", self._subscribe))
        self.app.add_handler(CommandHandler("unsubscribe", self._unsubscribe))

    async def _start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        await self._reply(
            update,
            "Football live scores bot is running.\n\n"
            "Commands:\n"
            "/live - show current live matches\n"
            "/match <fixture_id> - show one match with events\n"
            "/subscribe - notify this chat for new live goals/events\n"
            "/unsubscribe - stop notifications",
        )

    async def _help(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        await self._start(update, context)

    async def _live(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        try:
            payload = await self.sportmonks.livescores()
            message = format_livescores(as_fixtures(payload))
        except (httpx.HTTPError, ValueError) as exc:
            logger.exception("Failed to fetch live scores")
            message = f"Could not fetch live scores right now: {exc}"

        await self._reply(update, message)

    async def _match(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not context.args:
            await self._reply(update, "Usage: /match <fixture_id>")
            return

        try:
            fixture_id = int(context.args[0])
        except ValueError:
            await self._reply(update, "Fixture id must be a number.")
            return

        try:
            payload = await self.sportmonks.fixture(fixture_id)
            fixtures = as_fixtures(payload)
            message = format_fixture(fixtures[0]) if fixtures else "Match not found."
        except (httpx.HTTPError, ValueError, IndexError) as exc:
            logger.exception("Failed to fetch fixture %s", fixture_id)
            message = f"Could not fetch that match right now: {exc}"

        await self._reply(update, message)

    async def _subscribe(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not update.effective_chat:
            return
        await self._remember_current_events()
        self.store.add_chat(update.effective_chat.id)
        await self._reply(update, "This chat is now subscribed to live match updates.")

    async def _unsubscribe(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not update.effective_chat:
            return
        self.store.remove_chat(update.effective_chat.id)
        await self._reply(update, "This chat is unsubscribed.")

    async def _poll_live_events(self, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat_ids = self.store.chat_ids
        if not chat_ids:
            return

        try:
            payload = await self.sportmonks.livescores()
        except httpx.HTTPError:
            logger.exception("Failed to poll live events")
            return

        fixtures = as_fixtures(payload)
        seen = self.store.seen_event_ids
        new_seen: set[str] = set()
        notifications: list[str] = []

        for fixture in fixtures:
            notifications.extend(self._fixture_notifications(fixture, seen, new_seen))

        if new_seen:
            self.store.mark_seen(new_seen)

        for message in notifications:
            for chat_id in chat_ids:
                try:
                    await context.bot.send_message(
                        chat_id=chat_id,
                        text=message,
                        parse_mode=ParseMode.HTML,
                        disable_web_page_preview=True,
                    )
                except Exception:
                    logger.exception("Failed to send notification to chat %s", chat_id)

    def _fixture_notifications(
        self,
        fixture: dict[str, Any],
        seen: set[str],
        new_seen: set[str],
    ) -> list[str]:
        home, away = participants_by_location(fixture)
        home_name = home.get("name") or "Home"
        away_name = away.get("name") or "Away"
        team_names = {
            home.get("id"): home_name,
            away.get("id"): away_name,
        }

        messages: list[str] = []
        for event in sorted(fixture.get("events") or [], key=lambda item: item.get("id") or 0):
            fingerprint = event_fingerprint(fixture, event)
            new_seen.add(fingerprint)
            if fingerprint in seen:
                continue

            prefix = "Goal update" if event.get("type_id") == GOAL_TYPE_ID else "Match update"
            lines = [
                f"<b>{prefix}: {escape(home_name)} vs {escape(away_name)}</b>",
                format_event(event, team_names.get(event.get("participant_id"))),
                "",
                format_fixture(fixture, include_events=False),
            ]
            messages.append("\n".join(lines))

        return messages

    async def _remember_current_events(self) -> None:
        try:
            payload = await self.sportmonks.livescores()
        except httpx.HTTPError:
            logger.exception("Failed to snapshot current events during subscription")
            return

        event_ids: set[str] = set()
        for fixture in as_fixtures(payload):
            for event in fixture.get("events") or []:
                event_ids.add(event_fingerprint(fixture, event))

        if event_ids:
            self.store.mark_seen(event_ids)

    async def _reply(self, update: Update, message: str) -> None:
        if not update.message:
            return
        for chunk in self._message_chunks(message):
            await update.message.reply_text(
                chunk,
                parse_mode=ParseMode.HTML,
                disable_web_page_preview=True,
            )

    def _message_chunks(self, message: str, limit: int = 3900) -> list[str]:
        if len(message) <= limit:
            return [message]

        chunks: list[str] = []
        current = ""
        for block in message.split("\n\n"):
            next_value = block if not current else f"{current}\n\n{block}"
            if len(next_value) <= limit:
                current = next_value
                continue
            if current:
                chunks.append(current)
            current = block

        if current:
            chunks.append(current)
        return chunks
