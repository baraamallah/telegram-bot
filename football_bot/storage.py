from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class SubscriptionStore:
    def __init__(self, path: str) -> None:
        self._path = Path(path)
        self._data: dict[str, Any] = {
            "chat_ids": [],
            "seen_event_ids": [],
        }
        self.load()

    @property
    def chat_ids(self) -> set[int]:
        return {int(chat_id) for chat_id in self._data.get("chat_ids", [])}

    @property
    def seen_event_ids(self) -> set[str]:
        return {str(event_id) for event_id in self._data.get("seen_event_ids", [])}

    def add_chat(self, chat_id: int) -> None:
        chat_ids = self.chat_ids
        chat_ids.add(chat_id)
        self._data["chat_ids"] = sorted(chat_ids)
        self.save()

    def remove_chat(self, chat_id: int) -> None:
        chat_ids = self.chat_ids
        chat_ids.discard(chat_id)
        self._data["chat_ids"] = sorted(chat_ids)
        self.save()

    def mark_seen(self, event_ids: set[str]) -> None:
        seen = self.seen_event_ids | event_ids
        self._data["seen_event_ids"] = sorted(seen)[-5000:]
        self.save()

    def load(self) -> None:
        if not self._path.exists():
            return

        with self._path.open("r", encoding="utf-8") as file:
            self._data = json.load(file)

    def save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._path.open("w", encoding="utf-8") as file:
            json.dump(self._data, file, indent=2)
