from __future__ import annotations

import os
from pathlib import Path
import platform
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
BUILD = ROOT / "build"


def run() -> int:
    DIST.mkdir(parents=True, exist_ok=True)

    system = platform.system().lower()
    if system == "darwin":
        spec = BUILD / "mac.spec"
    elif system == "windows":
        spec = BUILD / "windows.spec"
    else:
        print("Unsupported OS for shipping build.", file=sys.stderr)
        return 2

    cmd = [sys.executable, "-m", "PyInstaller", "--clean", "--noconfirm", str(spec)]
    env = os.environ.copy()
    env.setdefault("PYTHONUTF8", "1")

    print("Running:", " ".join(cmd))
    return subprocess.call(cmd, cwd=str(ROOT), env=env)


if __name__ == "__main__":
    raise SystemExit(run())
