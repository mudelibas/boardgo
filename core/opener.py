"""Open files, folders and the app's own web pages with the system's default app."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import webbrowser

from core.about import LINKS, notices_file


def open_path(path: str | Path) -> None:
    target = str(path)
    try:
        if sys.platform == "darwin":
            subprocess.Popen(["open", target])
        elif os.name == "nt":
            os.startfile(target)  # type: ignore[attr-defined]
        else:
            subprocess.Popen(["xdg-open", target])
    except OSError:
        pass


def open_link(name: str) -> None:
    webbrowser.open(LINKS[name])


def open_notices() -> None:
    p = notices_file()
    if p:
        open_path(p)
    else:  # running from source
        open_link("license")
