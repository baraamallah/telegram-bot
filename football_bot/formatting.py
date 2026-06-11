from __future__ import annotations

from html import escape
from typing import Any

GOAL_TYPE_ID = 14
YELLOW_CARD_TYPE_ID = 19
RED_CARD_TYPE_ID = 20
SUBSTITUTION_TYPE_ID = 18
PENALTY_TYPE_ID = 10


def as_fixtures(payload: dict[str, Any]) -> list[dict[str, Any]]:
    data = payload.get("data", [])
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return [data]
    return []


def participants_by_location(fixture: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    home: dict[str, Any] = {}
    away: dict[str, Any] = {}

    for participant in fixture.get("participants") or []:
        location = ((participant.get("meta") or {}).get("location") or "").lower()
        if location == "home":
            home = participant
        elif location == "away":
            away = participant

    return home, away


def current_score(fixture: dict[str, Any]) -> tuple[int, int]:
    home_goals = 0
    away_goals = 0

    for score in fixture.get("scores") or []:
        if score.get("description") != "CURRENT":
            continue
        score_data = score.get("score") or {}
        participant = score_data.get("participant")
        goals = int(score_data.get("goals") or 0)
        if participant == "home":
            home_goals = goals
        elif participant == "away":
            away_goals = goals

    return home_goals, away_goals


def match_minute(fixture: dict[str, Any]) -> str:
    ticking_periods = [
        period for period in fixture.get("periods") or [] if period.get("ticking") is True
    ]
    period = ticking_periods[-1] if ticking_periods else None
    if not period and fixture.get("periods"):
        period = sorted(
            fixture["periods"],
            key=lambda item: item.get("sort_order") or 0,
        )[-1]

    if not period:
        return "Not started"

    minutes = period.get("minutes")
    if minutes is None:
        return str(period.get("description") or "Live")

    added = period.get("time_added")
    if added:
        return f"{minutes}+{added}'"
    return f"{minutes}'"


def event_minute(event: dict[str, Any]) -> str:
    minute = event.get("minute")
    extra = event.get("extra_minute")
    if minute is None:
        return ""
    if extra:
        return f"{minute}+{extra}'"
    return f"{minute}'"


def event_icon(event: dict[str, Any]) -> str:
    type_id = event.get("type_id")
    if type_id == GOAL_TYPE_ID:
        return "GOAL"
    if type_id == YELLOW_CARD_TYPE_ID:
        return "YC"
    if type_id == RED_CARD_TYPE_ID:
        return "RC"
    if type_id == SUBSTITUTION_TYPE_ID:
        return "SUB"
    if type_id == PENALTY_TYPE_ID:
        return "PEN"
    return "EVENT"


def format_event(event: dict[str, Any], team_name: str | None = None) -> str:
    bits = [event_icon(event)]
    minute = event_minute(event)
    if minute:
        bits.append(minute)

    player = event.get("player_name") or "Unknown player"
    line = f"{' '.join(bits)} - {escape(player)}"

    related = event.get("related_player_name")
    if related:
        if event.get("type_id") == SUBSTITUTION_TYPE_ID:
            line += f" for {escape(str(related))}"
        else:
            line += f" (assist: {escape(str(related))})"

    result = event.get("result")
    if result:
        line += f" [{escape(str(result))}]"

    info = event.get("info")
    if info:
        line += f" - {escape(str(info))}"

    if team_name:
        line += f" - {escape(team_name)}"

    return line


def format_fixture(fixture: dict[str, Any], include_events: bool = True) -> str:
    home, away = participants_by_location(fixture)
    home_name = home.get("name") or "Home"
    away_name = away.get("name") or "Away"
    home_score, away_score = current_score(fixture)
    league = (fixture.get("league") or {}).get("name") or "Unknown league"
    venue = fixture.get("venue") or {}

    title = f"<b>{escape(home_name)} {home_score}-{away_score} {escape(away_name)}</b>"
    lines = [
        title,
        f"{escape(league)} | {escape(match_minute(fixture))}",
    ]

    if venue.get("name"):
        location = venue.get("city_name")
        venue_text = venue["name"] if not location else f"{venue['name']}, {location}"
        lines.append(f"Venue: {escape(str(venue_text))}")

    if include_events:
        team_names = {
            home.get("id"): home_name,
            away.get("id"): away_name,
        }
        events = sorted(
            fixture.get("events") or [],
            key=lambda item: (
                item.get("minute") if item.get("minute") is not None else 999,
                item.get("sort_order") or 0,
                item.get("id") or 0,
            ),
        )
        if events:
            lines.append("")
            lines.append("<b>Events</b>")
            for event in events[-10:]:
                lines.append(format_event(event, team_names.get(event.get("participant_id"))))

    return "\n".join(lines)


def format_livescores(fixtures: list[dict[str, Any]]) -> str:
    if not fixtures:
        return "No live football matches found right now."

    return "\n\n".join(format_fixture(fixture, include_events=False) for fixture in fixtures)


def event_fingerprint(fixture: dict[str, Any], event: dict[str, Any]) -> str:
    event_id = event.get("id")
    if event_id is not None:
        return f"{fixture.get('id')}:{event_id}"

    return ":".join(
        str(value)
        for value in [
            fixture.get("id"),
            event.get("type_id"),
            event.get("minute"),
            event.get("player_id"),
            event.get("result"),
        ]
    )
