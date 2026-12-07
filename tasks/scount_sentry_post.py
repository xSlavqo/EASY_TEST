"""
Zadanie: scount_sentry_post — wejście w SSP i zużywanie prób scouta.
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from game import go_to_city
from input import (
    click_region,
    find_and_click,
    find_on_screen,
    press_key,
    wait_for_any_on_screen,
)
from log import logger
from state.stop import check_stop, sleep as stop_sleep

# in_ssp: 0.99 bywa za ostre (noc / lekko inny UI).
_IN_SSP_THRESHOLD = 0.98


def scount_sentry_post() -> bool:
    """Wejdź w SSP i zużywaj próby. True = OK; False = manager wyłącza task."""
    if not _ssp_entry():
        # Soft-skip: budynek/wejście niedostępne — nie failuj cyklu.
        logger.warning("scount_sentry_post — nie udało się wejść do SSP")
        return True

    ssp_dir = _ROOT / "templates" / "ssp"
    # ssp_fast_help = „Szybka pomoc” (opcjonalny), ssp_try2 = „Odbierz wszystko”.
    fast_help = ssp_dir / "ssp_fast_help.png"
    try2 = ssp_dir / "ssp_try2.png"
    round_buttons = [fast_help, try2]

    while True:
        check_stop()

        use_hit = wait_for_any_on_screen(round_buttons, timeout=5.0)
        if use_hit is not None:
            hit_index, hit_rect = use_hit

            if hit_index == 0:
                # Szybka pomoc — klik; jeśli zostaje, brak energii.
                click_region(*hit_rect)
                stop_sleep(random.uniform(0.5, 1.5))
                if find_on_screen(fast_help, timeout=1.5):
                    logger.info(
                        "scount_sentry_post — brak energii (fast help zostaje)"
                    )
                    return True
                if not find_and_click(try2, timeout=5.0):
                    if _ssp_popup_close():
                        continue
                    return True
            else:
                # Od razu „Odbierz wszystko” (bez fast help).
                click_region(*hit_rect)

            stop_sleep(random.uniform(0.5, 1.5))
            press_key("esc")
            stop_sleep(random.uniform(2.0, 3.5))
            continue

        # Brak przycisków — może popup sklepu; zamknij i spróbuj jeszcze raz.
        if _ssp_popup_close():
            continue

        # Brak fast_help/try2 i brak popupu → koniec (próby wyczerpane / panel pusty).
        return True


def _ssp_entry() -> bool:
    """
    Wejdź w Sentry Post, albo True gdy już jesteśmy w środku (in_ssp.png).

    ssp_enter: próg 1.00 → 0.88 co 0.02 (7 prób), każde szukanie max 3 s.
    Po kliknięciu ufamy wejściu — fast_help/try2 albo sam True.
    """
    ssp_dir = _ROOT / "templates" / "ssp"
    in_ssp = ssp_dir / "in_ssp.png"
    sentry_enter = ssp_dir / "ssp_enter.png"

    if find_on_screen(
        in_ssp, timeout=1.5, threshold=_IN_SSP_THRESHOLD
    ):
        return True

    if not go_to_city():
        logger.error("ssp_entry — nie udało się przejść do miasta")
        return False
    stop_sleep(random.uniform(0.5, 1.0))

    # 1.00, 0.98, …, 0.88 — 7 prób, każde okno szukania 3 s.
    thresholds = [1.0 - 0.02 * i for i in range(7)]
    for threshold in thresholds:
        check_stop()
        if not find_and_click(sentry_enter, timeout=3.0, threshold=threshold):
            continue

        stop_sleep(random.uniform(3.0, 4.7))
        return True

    logger.warning("ssp_entry — nie znaleziono ssp_enter.png (1.00→0.88)")
    return False


def _ssp_popup_close() -> bool:
    """
    Gdy widać ssp_popup.png — kliknij X i wróć True.
    Brak popupu → False (to nie błąd).
    """
    shop_popup = _ROOT / "templates" / "ssp" / "ssp_popup.png"

    if not find_on_screen(shop_popup, timeout=1.5):
        return False

    # Przycisk zamknięcia popupu (coord_picker 1920×1080).
    popup_close_btn = (1514, 259, 34, 30)
    click_region(*popup_close_btn)
    stop_sleep(random.uniform(0.5, 1.0))
    return True
