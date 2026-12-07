"""Jedna instancja main_easy_test.py — Windows named mutex."""

from __future__ import annotations

import ctypes
import sys

_ERROR_ALREADY_EXISTS = 183
_MUTEX_NAME = "Local\\EASY_TEST_main_easy_test"

# Trzymamy uchwyt do końca procesu — inaczej mutex znika.
_handle: int | None = None


def acquire_or_exit() -> None:
    """Druga kopia main_easy_test.py → komunikat i exit(1)."""
    global _handle
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.CreateMutexW(None, False, _MUTEX_NAME)
    if not handle:
        print("nie udało się utworzyć blokady instancji", file=sys.stderr)
        sys.exit(1)
    if kernel32.GetLastError() == _ERROR_ALREADY_EXISTS:
        print(
            "main_easy_test.py już działa — druga instancja zatrzymana",
            file=sys.stderr,
        )
        sys.exit(1)
    _handle = handle
