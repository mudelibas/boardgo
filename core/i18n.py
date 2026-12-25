"""
Interface languages. The English text in the code is the key; locales/<code>.json
holds the translations. The app follows the computer's language, or English.
"""
from __future__ import annotations

import ctypes
from ctypes import util
import json
import locale
import os
from pathlib import Path
import sys

LANGUAGES = ("en", "tr", "de", "fr", "es", "it", "pt", "ru")
LOCALES = Path(__file__).resolve().parents[1] / "locales"


def _mac_language() -> str:
    # Also honours a language chosen for BoardGo alone in System Settings.
    cf = ctypes.CDLL(util.find_library("CoreFoundation"))
    cf.CFLocaleCopyPreferredLanguages.restype = ctypes.c_void_p
    cf.CFArrayGetCount.argtypes = [ctypes.c_void_p]
    cf.CFArrayGetCount.restype = ctypes.c_long
    cf.CFArrayGetValueAtIndex.argtypes = [ctypes.c_void_p, ctypes.c_long]
    cf.CFArrayGetValueAtIndex.restype = ctypes.c_void_p
    cf.CFStringGetCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_uint32]
    cf.CFStringGetCString.restype = ctypes.c_bool
    cf.CFRelease.argtypes = [ctypes.c_void_p]
    languages = cf.CFLocaleCopyPreferredLanguages()
    if not languages:
        return ""
    try:
        buf = ctypes.create_string_buffer(64)
        utf8 = 0x08000100
        if cf.CFArrayGetCount(languages) and cf.CFStringGetCString(
            cf.CFArrayGetValueAtIndex(languages, 0), buf, len(buf), utf8
        ):
            return buf.value.decode()
        return ""
    finally:
        cf.CFRelease(languages)


def system_language() -> str:
    forced = os.environ.get("BOARDGO_LANG")
    if forced:
        return forced
    try:
        if sys.platform == "darwin":
            return _mac_language()
        if os.name == "nt":
            return locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage(), "")
    except Exception:  # noqa: BLE001 (a missing system call must not stop the app)
        return ""
    return os.environ.get("LC_ALL") or os.environ.get("LANG") or ""


def pick(system: str) -> str:
    code = system.replace("_", "-").split("-")[0].lower()
    return code if code in LANGUAGES else "en"


def load(code: str) -> dict[str, str]:
    if code == "en":
        return {}
    try:
        return json.loads((LOCALES / f"{code}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


LANGUAGE = pick(system_language())
_texts = load(LANGUAGE)


def t(text: str, **values: object) -> str:
    """The text in the interface language, with {placeholders} filled in."""
    text = _texts.get(text, text)
    return text.format(**values) if values else text
