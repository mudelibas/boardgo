from __future__ import annotations

from dataclasses import dataclass
import os
import re
from typing import Any

import requests


@dataclass(frozen=True)
class UpdateInfo:
    version: str
    download_url: str
    release_notes: str | None = None


def get_current_version(project_root: str) -> str:
    try:
        with open(os.path.join(project_root, "VERSION"), "r", encoding="utf-8") as f:
            v = f.read().strip()
            return v or "0.0.0"
    except Exception:
        return "0.0.0"


def _parse_version(v: str) -> tuple[int, int, int]:
    m = re.match(r"^\s*(\d+)\.(\d+)\.(\d+)", v.strip())
    if not m:
        return (0, 0, 0)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)))


def is_newer(remote: str, current: str) -> bool:
    return _parse_version(remote) > _parse_version(current)


def check_for_update(url: str, current_version: str, timeout_s: int = 8) -> UpdateInfo | None:
    """
    Fetch either a GitHub "latest release" response
      (https://api.github.com/repos/OWNER/REPO/releases/latest)
    or a plain JSON file:
      { "version": "...", "download_url": "...", "release_notes": "..." }
    Returns UpdateInfo if the remote version is newer, else None.
    Only https download links are accepted.
    """
    if not url.startswith("https://"):
        return None
    r = requests.get(
        url, headers={"Accept": "application/json", "User-Agent": "BoardGo"}, timeout=timeout_s
    )
    r.raise_for_status()
    data: dict[str, Any] = r.json()

    if "tag_name" in data:  # GitHub release
        remote_version = str(data.get("tag_name") or "").strip().lstrip("vV")
        download_url = str(data.get("html_url") or "").strip()
        release_notes = data.get("body")
        if not download_url.startswith("https://github.com/"):
            return None
    else:
        remote_version = str(data.get("version") or "").strip()
        download_url = str(data.get("download_url") or "").strip()
        release_notes = data.get("release_notes")

    if not remote_version or not download_url.startswith("https://"):
        return None
    if not is_newer(remote_version, current_version):
        return None
    return UpdateInfo(
        version=".".join(map(str, _parse_version(remote_version))),
        download_url=download_url,
        release_notes=str(release_notes) if release_notes else None,
    )
