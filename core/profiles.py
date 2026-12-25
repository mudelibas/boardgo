from __future__ import annotations

import json
import os
from pathlib import Path
import platform
from typing import Any


APP_NAME = "BoardGo"


def _app_data_dir() -> Path:
    system = platform.system().lower()
    if system == "darwin":
        base = Path.home() / "Library" / "Application Support"
    elif system == "windows":
        base = Path(os.environ.get("APPDATA") or (Path.home() / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share"))
    p = base / APP_NAME
    old = base / "Packboard"  # folder name used by earlier builds
    if not p.exists() and old.is_dir():
        old.rename(p)
    p.mkdir(parents=True, exist_ok=True)
    return p


def settings_path() -> Path:
    return _app_data_dir() / "settings.json"


def read_settings() -> dict[str, Any]:
    p = settings_path()
    if not p.exists():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def write_settings(settings: dict[str, Any]) -> None:
    try:
        settings_path().write_text(json.dumps(settings, indent=2), encoding="utf-8")
    except OSError:
        pass  # preferences are a convenience; never stop an export over them


def get_check_updates_on_launch() -> bool:
    return read_settings().get("check_updates_on_launch") is not False


def set_check_updates_on_launch(enabled: bool) -> None:
    s = read_settings()
    s["check_updates_on_launch"] = bool(enabled)
    write_settings(s)


def get_last_output_folder() -> str | None:
    s = read_settings()
    v = s.get("last_output_folder")
    return str(v) if v else None


def set_last_output_folder(path: str) -> None:
    s = read_settings()
    s["last_output_folder"] = path
    write_settings(s)
