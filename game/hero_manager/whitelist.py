"""Whitelist postaci — nick + uid w data/heroes.json."""

from __future__ import annotations

from pathlib import Path

from state.task_defs import TASK_IDS
from state.store import get_data, save_data

_ROOT = Path(__file__).resolve().parent.parent.parent
HEROES_PATH = _ROOT / "data" / "heroes.json"

GATHER_RSS_LEVEL_MIN = 1
GATHER_RSS_LEVEL_MAX = 10
DEFAULT_GATHER_RSS_LEVEL = 8


def add_hero(nick: str, uid: str) -> bool:
    """Dopisz parę nick+uid. False gdy puste pola, uid nie z cyfr albo duplikat."""
    nick = nick.strip()
    uid = uid.strip()
    if not nick or not uid.isdigit():
        return False
    items = load_whitelist()
    for entry in items:
        if entry["uid"] == uid and entry["nick"] == nick:
            return False
    items.append(
        {
            "uid": uid,
            "nick": nick,
            "enabled": True,
            "gather_rss_level": DEFAULT_GATHER_RSS_LEVEL,
            "alliance_tag": "",
        }
    )
    save_data(HEROES_PATH, "whitelist", items)
    return True


def remove_hero(nick: str, uid: str) -> None:
    """Usuń parę nick+uid z listy."""
    items = [
        entry
        for entry in load_whitelist()
        if not (entry["uid"] == uid and entry["nick"] == nick)
    ]
    save_data(HEROES_PATH, "whitelist", items)


def set_hero_enabled(nick: str, uid: str, enabled: bool) -> None:
    """Włącz / wyłącz postać. Zostaje na liście, bot ją pomija gdy False."""
    items = load_whitelist()
    for entry in items:
        if entry["uid"] == uid and entry["nick"] == nick:
            entry["enabled"] = bool(enabled)
            break
    save_data(HEROES_PATH, "whitelist", items)


def set_hero_gather_rss_level(nick: str, uid: str, level: int) -> None:
    """Ustaw poziom nodów RSS (1–10) u postaci."""
    level = max(
        GATHER_RSS_LEVEL_MIN,
        min(GATHER_RSS_LEVEL_MAX, int(level)),
    )
    items = load_whitelist()
    for entry in items:
        if entry["uid"] == uid and entry["nick"] == nick:
            entry["gather_rss_level"] = level
            break
    save_data(HEROES_PATH, "whitelist", items)


def set_hero_alliance_tag(nick: str, uid: str, tag: str) -> None:
    """Ustaw skrót sojuszu do join_alliance (bez nawiasów, bez zmiany wielkości liter)."""
    tag = _parse_alliance_tag(tag)
    items = load_whitelist()
    for entry in items:
        if entry["uid"] == uid and entry["nick"] == nick:
            entry["alliance_tag"] = tag
            break
    save_data(HEROES_PATH, "whitelist", items)


def set_all_heroes_alliance_tag(tag: str) -> int:
    """Ustaw ten sam skrót sojuszu u wszystkich postaci. Zwraca liczbę wpisów."""
    tag = _parse_alliance_tag(tag)
    items = load_whitelist()
    for entry in items:
        entry["alliance_tag"] = tag
    save_data(HEROES_PATH, "whitelist", items)
    return len(items)


def set_hero_task(nick: str, uid: str, task_id: str, enabled: bool) -> None:
    """Włącz / wyłącz pojedynczy task u postaci."""
    if task_id not in TASK_IDS:
        return
    items = load_whitelist()
    for entry in items:
        if entry["uid"] == uid and entry["nick"] == nick:
            tasks = dict(entry.get("tasks", {}))
            tasks[task_id] = bool(enabled)
            entry["tasks"] = tasks
            break
    save_data(HEROES_PATH, "whitelist", items)


def _parse_gather_rss_level(raw: object) -> int:
    """Poziom nodów RSS z JSON — 1..10 albo domyślnie."""
    if raw is None:
        return DEFAULT_GATHER_RSS_LEVEL
    try:
        level = int(raw)
    except (TypeError, ValueError):
        return DEFAULT_GATHER_RSS_LEVEL
    return max(GATHER_RSS_LEVEL_MIN, min(GATHER_RSS_LEVEL_MAX, level))


def _parse_alliance_tag(raw: object) -> str:
    """Skrót sojuszu z JSON — bez nawiasów [MZ1]→MZ1, bez zmiany wielkości liter."""
    if raw is None:
        return ""
    return str(raw).strip().strip("[]").strip()


def _parse_tasks(raw: object) -> dict[str, bool]:
    """tasks z JSON — tylko znane klucze i wartości bool."""
    if not isinstance(raw, dict):
        return {}
    tasks: dict[str, bool] = {}
    for key, value in raw.items():
        if key not in TASK_IDS:
            continue
        if value is True or value is False:
            tasks[key] = bool(value)
    return tasks


def load_whitelist() -> list[dict]:
    """Lista wpisów {"uid", "nick", "enabled", "tasks?"} z dysku."""
    raw = get_data(HEROES_PATH, "whitelist", default=[])
    if not isinstance(raw, list):
        return []
    items: list[dict] = []
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        uid = str(entry.get("uid", "")).strip()
        nick = str(entry.get("nick", "")).strip()
        if not uid.isdigit() or not nick:
            continue
        enabled = entry.get("enabled", True)
        if enabled is not True and enabled is not False:
            enabled = True
        tasks = _parse_tasks(entry.get("tasks"))
        gather_rss_level = _parse_gather_rss_level(entry.get("gather_rss_level"))
        alliance_tag = _parse_alliance_tag(entry.get("alliance_tag"))
        item: dict = {
            "uid": uid,
            "nick": nick,
            "enabled": bool(enabled),
            "gather_rss_level": gather_rss_level,
            "alliance_tag": alliance_tag,
        }
        if tasks:
            item["tasks"] = tasks
        items.append(item)
    return items
