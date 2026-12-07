"""
Harmonogram Windows: start bota przy logowaniu z uprawnieniami admina.

Nie ustawia się sam — tylko na klik „Utwórz harmonogram” w panelu.
"""

from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

from log import logger

_ROOT = Path(__file__).resolve().parent
_TASK_NAME = "EASY_TEST_bot"
_STARTUP_BAT_NAME = "EASY_TEST_bot.bat"


def _is_admin() -> bool:
    """True = proces ma prawa administratora."""
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def _startup_bat_path() -> Path | None:
    """Stary launcher z shell:startup (do usunięcia przy migracji)."""
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return None
    return (
        Path(appdata)
        / "Microsoft"
        / "Windows"
        / "Start Menu"
        / "Programs"
        / "Startup"
        / _STARTUP_BAT_NAME
    )


def _task_xml() -> str:
    """XML zadania: przy logowaniu, HighestAvailable, katalog projektu."""
    python = escape(str(Path(sys.executable).resolve()))
    workdir = escape(str(_ROOT))
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>EASY_TEST — start panelu i bota po logowaniu (admin)</Description>
  </RegistrationInfo>
  <Triggers>
    <LogonTrigger>
      <Enabled>true</Enabled>
    </LogonTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>HighestAvailable</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <AllowHardTerminate>true</AllowHardTerminate>
    <StartWhenAvailable>true</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>false</RunOnlyIfNetworkAvailable>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>true</Enabled>
    <Hidden>false</Hidden>
    <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
    <Priority>7</Priority>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>{python}</Command>
      <Arguments>main_easy_test.py</Arguments>
      <WorkingDirectory>{workdir}</WorkingDirectory>
    </Exec>
  </Actions>
</Task>
"""


def _remove_legacy_startup_bat() -> None:
    """Usuń stary .bat z Autostartu, jeśli został po poprzedniej wersji."""
    path = _startup_bat_path()
    if path is None or not path.is_file():
        return
    try:
        path.unlink()
        logger.info("usunięto stary launcher z Autostartu: %s", path)
    except OSError as exc:
        logger.warning("nie udało się usunąć starego Autostartu (%s): %s", path, exc)


def _run_ps1(script_path: Path) -> int:
    """Odpal .ps1; bez admina — jedno UAC (RunAs), żeby /RL HIGHEST przeszło."""
    if _is_admin():
        completed = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(script_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if completed.stdout.strip():
            logger.info("%s", completed.stdout.strip())
        if completed.stderr.strip():
            logger.warning("%s", completed.stderr.strip())
        return int(completed.returncode)

    # Jedno pytanie UAC — tylko przy kliknięciu przycisku.
    inner = (
        f"-NoProfile -ExecutionPolicy Bypass -File \"{script_path}\""
    )
    cmd = (
        f"$p = Start-Process -FilePath powershell -Verb RunAs -Wait -PassThru "
        f"-ArgumentList '{inner}'; exit $p.ExitCode"
    )
    completed = subprocess.run(
        ["powershell", "-NoProfile", "-Command", cmd],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.stdout.strip():
        logger.info("%s", completed.stdout.strip())
    if completed.stderr.strip():
        logger.warning("%s", completed.stderr.strip())
    return int(completed.returncode)


def install_logon_task() -> str:
    """
    Utwórz / nadpisz zadanie Harmonogramu (logon + admin).
    Zwraca krótki komunikat do UI.
    """
    if sys.platform != "win32":
        return "Autostart Harmonogramu działa tylko na Windows"

    xml_path: Path | None = None
    ps1_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-16",
            suffix=".xml",
            delete=False,
        ) as xml_file:
            xml_file.write(_task_xml())
            xml_path = Path(xml_file.name)

        ps1_body = (
            "$ErrorActionPreference = 'Stop'\n"
            f'schtasks /Create /TN "{_TASK_NAME}" /XML "{xml_path}" /F\n'
            "if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }\n"
            "exit 0\n"
        )
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            suffix=".ps1",
            delete=False,
        ) as ps1_file:
            ps1_file.write(ps1_body)
            ps1_path = Path(ps1_file.name)

        code = _run_ps1(ps1_path)
        if code != 0:
            msg = (
                f"nie utworzono zadania (kod {code}) — "
                "zaakceptuj UAC albo odpal panel jako admin"
            )
            logger.error("%s", msg)
            return msg

        _remove_legacy_startup_bat()
        msg = f"zadanie Harmonogramu OK: {_TASK_NAME} (logon + admin)"
        logger.info("%s", msg)
        return msg
    except OSError as exc:
        msg = f"błąd ustawiania Harmonogramu: {exc}"
        logger.error("%s", msg)
        return msg
    finally:
        for path in (xml_path, ps1_path):
            if path is None:
                continue
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
