"""
Zadanie: join_alliance — dołączenie do sojuszu po skrócie z karty WWW.
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from client import activate_window
from game.hero_manager import manager
from game.hero_manager.hero import Hero
from input import (
    click_region,
    find_and_click,
    find_on_screen,
    press_key,
    type_text,
    wait_for_any_on_screen,
)
from log import logger
from state.stop import sleep as stop_sleep

_ALLIANCE_DIR = _ROOT / "templates" / "alliance"
_JOIN = _ALLIANCE_DIR / "join.png"
_TRY_SEARCH = _ALLIANCE_DIR / "try_search.png"
_APPLY = _ALLIANCE_DIR / "apply.png"
_JOIN_NOW = _ALLIANCE_DIR / "join_now.png"
_ALLY_TERRITORY_MENU = _ALLIANCE_DIR / "ally_territory_menu.png"

# Indeksy w wait_for_any: 0 = apply, 1 = join_now.
_RESULT_BUTTONS = (_APPLY, _JOIN_NOW)

# Pole skrótu — klik w prawo, żeby kursor był na końcu tekstu (backspace czyści całość).
_TAG_INPUT_REGION = (591, 431, 475, 14)
_ACTION_DELAY = (0.5, 1.2)
_CLICK_TIMEOUT = 10.0
_RESULT_TIMEOUT = 15.0
_TERRITORY_TIMEOUT = 8.0
_CLEAR_BACKSPACES = 8
_MAX_SEARCH_TRIES = 2


def join_alliance() -> bool:
    """
    True = OK / skip / aplikacja / pełny sojusz.
    False = błąd UI (manager wyłącza task u hero).
    """
    hero = Hero.current()
    if hero is None:
        logger.warning("join_alliance — brak zalogowanego hero")
        return True

    tag = (hero.alliance_tag or "").strip().strip("[]").strip()
    if not tag:
        return True
    if manager.is_in_alliance():
        return True

    activate_window("game")
    press_key("o")
    stop_sleep(random.uniform(*_ACTION_DELAY))

    if not find_and_click(_JOIN, timeout=_CLICK_TIMEOUT):
        logger.error("join_alliance — brak join.png")
        return False
    stop_sleep(random.uniform(*_ACTION_DELAY))

    found = None
    for attempt in range(1, _MAX_SEARCH_TRIES + 1):
        if not _type_tag_and_search(tag, clear=(attempt > 1)):
            return False
        found = wait_for_any_on_screen(
            list(_RESULT_BUTTONS),
            timeout=_RESULT_TIMEOUT,
        )
        if found is not None:
            break
        logger.warning(
            "join_alliance — brak apply/join_now (próba %s/%s), czyszczę pole",
            attempt,
            _MAX_SEARCH_TRIES,
        )

    if found is None:
        logger.error("join_alliance — brak apply.png / join_now.png")
        return False

    idx, rect = found
    click_region(*rect)
    stop_sleep(random.uniform(*_ACTION_DELAY))

    if idx == 0:
        # Aplikacja — czekamy na akceptację, koniec rundy.
        logger.info("join_alliance — %s złożył aplikację do [%s]", hero.nick, tag)
        return True

    # join_now — od razu do sojuszu albo pełny sojusz mimo whitelisty.
    if find_on_screen(_ALLY_TERRITORY_MENU, timeout=_TERRITORY_TIMEOUT):
        hero.alliance = tag
        manager.save_heroes_runtime()
        logger.info("join_alliance — %s dołączył do [%s]", hero.nick, tag)
        return True

    logger.info(
        "join_alliance — %s join_now do [%s], ale brak ally_territory_menu (pełny?)",
        hero.nick,
        tag,
    )
    return True


def _type_tag_and_search(tag: str, *, clear: bool) -> bool:
    """Klik pola skrótu, opcjonalnie 8× backspace, wpisz tag, klik Szukaj."""
    click_region(*_TAG_INPUT_REGION)
    stop_sleep(random.uniform(0.3, 0.7))

    if clear:
        for _ in range(_CLEAR_BACKSPACES):
            press_key("backspace")
            stop_sleep(random.uniform(0.05, 0.12))
        stop_sleep(random.uniform(0.2, 0.4))

    type_text(tag)
    stop_sleep(random.uniform(*_ACTION_DELAY))

    if not find_and_click(_TRY_SEARCH, timeout=_CLICK_TIMEOUT):
        logger.error("join_alliance — brak try_search.png")
        return False
    stop_sleep(random.uniform(*_ACTION_DELAY))
    return True
