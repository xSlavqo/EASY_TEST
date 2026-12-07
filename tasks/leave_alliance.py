"""
Zadanie: leave_alliance — wyjście ze złego sojuszu (OCR ≠ alliance_tag z WWW).
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from client import activate_window
from game import go_to_alliance_menu
from game.hero_manager import manager
from game.hero_manager.hero import Hero
from input import click_region, find_and_click
from log import logger
from state.stop import sleep as stop_sleep

_ALLIANCE_DIR = _ROOT / "templates" / "alliance"
_LEAVE = _ALLIANCE_DIR / "leave_alliance.png"
_LEAVE_CONFIRM = _ALLIANCE_DIR / "leave_alliance_confirm.png"

# Ustawienia sojuszu w menu (po O) — klik bez szablonu.
_ALLY_SETTINGS_REGION = (1462, 118, 163, 24)

_CLICK_TIMEOUT = 10.0
_ACTION_DELAY = (0.5, 1.2)


def _norm_ally_tag(raw: str | None) -> str:
    """OCR bywa [MZ1], WWW daje MZ1 — porównujemy bez nawiasów."""
    return (raw or "").strip().strip("[]").strip()


def leave_alliance() -> bool:
    """
    True = OK / skip (już dobry sojusz / brak sojuszu / brak tagu).
    False = błąd UI. Po wyjściu od razu join_alliance (bez skanu OCR).
    """
    hero = Hero.current()
    if hero is None:
        logger.warning("leave_alliance — brak zalogowanego hero")
        return True

    tag = _norm_ally_tag(hero.alliance_tag)
    if not tag:
        return True
    if not manager.is_in_alliance():
        return True

    current = _norm_ally_tag(hero.alliance)
    if current.casefold() == tag.casefold():
        return True

    logger.info(
        "leave_alliance — %s w [%s], cel [%s] — wychodzę",
        hero.nick,
        current,
        tag,
    )

    activate_window("game")
    if not go_to_alliance_menu():
        return False
    if not manager.is_in_alliance():
        return True

    stop_sleep(random.uniform(*_ACTION_DELAY))
    click_region(*_ALLY_SETTINGS_REGION)
    stop_sleep(random.uniform(*_ACTION_DELAY))

    if not find_and_click(_LEAVE, timeout=_CLICK_TIMEOUT):
        logger.error("leave_alliance — brak leave_alliance.png")
        return False
    stop_sleep(random.uniform(*_ACTION_DELAY))

    if not find_and_click(_LEAVE_CONFIRM, timeout=_CLICK_TIMEOUT):
        logger.error("leave_alliance — brak leave_alliance_confirm.png")
        return False
    stop_sleep(random.uniform(*_ACTION_DELAY))

    # Bez OCR — flaga „brak”, żeby join_alliance od razu wszedł w nowy tag.
    manager.mark_not_in_alliance()
    logger.info("leave_alliance — %s wyszedł, dalej join", hero.nick)
    return True
