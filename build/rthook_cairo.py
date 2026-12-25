# PyInstaller runtime hook: let cairocffi find the cairo library bundled in the app.
import ctypes.util
import os
import sys

_base = getattr(sys, "_MEIPASS", None)
_names = {"cairo-2", "cairo", "libcairo-2"}
_files = ("libcairo.2.dylib", "libcairo-2.dll")
_orig = ctypes.util.find_library


def _find_library(name):
    if _base and name in _names:
        for f in _files:
            p = os.path.join(_base, f)
            if os.path.exists(p):
                return p
    return _orig(name)


ctypes.util.find_library = _find_library
