"""Pilnuj launchera w folderze Autostart Windows (przy starcie procesu)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from log import logger

_ROOT = Path(__file__).resolve().parent
_STARTUP_BAT_NAME = "EASY_TEST_bot.bat"


def _startup_dir() -> Path:
    """Folder Autostart bieżącego użytkownika Windows."""
    appdata = os.environ.get("APPDATA")
    if not appdata:
        raise OSError("brak APPDATA — nie da się znaleźć Autostartu")
    return (
        Path(appdata)
        / "Microsoft"
        / "Windows"
        / "Start Menu"
        / "Programs"
        / "Startup"
    )


def _launcher_bat_text() -> str:
    """Treść .bat ze ścieżkami absolutnymi (po skopiowaniu do Autostartu %~dp0 nie zadziała)."""
    python = sys.executable
    return (
        "@echo off\r\n"
        f'cd /d "{_ROOT}"\r\n'
        f'"{python}" main.py\r\n'
    )


def ensure_windows_autostart() -> None:
    """
    Jeśli w Autostarcie nie ma launchera — utwórz EASY_TEST_bot.bat.
    Tylko Windows; przy istniejącym pliku nic nie robi.
    """
    if sys.platform != "win32":
        return
    try:
        startup = _startup_dir()
        target = startup / _STARTUP_BAT_NAME
        if target.is_file():
            return
        startup.mkdir(parents=True, exist_ok=True)
        target.write_text(_launcher_bat_text(), encoding="utf-8")
        logger.info("dodano launcher do Autostartu: %s", target)
    except OSError as exc:
        logger.error("nie udało się ustawić Autostartu: %s", exc)
