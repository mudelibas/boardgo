"""Mac details Tk leaves out: its own menu items in the interface language, and light windows."""
from __future__ import annotations

import ctypes
from ctypes import util
import sys

from core.i18n import t


def _load():
    objc = ctypes.CDLL(util.find_library("objc"))
    objc.objc_getClass.restype = objc.sel_registerName.restype = ctypes.c_void_p
    objc.objc_getClass.argtypes = objc.sel_registerName.argtypes = [ctypes.c_char_p]
    return objc


_objc = _load() if sys.platform == "darwin" else None


def _send(obj, name: str, *args, returns=ctypes.c_void_p, takes=()):
    call = ctypes.CFUNCTYPE(returns, ctypes.c_void_p, ctypes.c_void_p, *takes)(("objc_msgSend", _objc))
    return call(obj, _objc.sel_registerName(name.encode()), *args)


# BoardGo has one window, so the tab commands macOS adds do nothing.
_TAB_COMMANDS = {"Show Previous Tab", "Show Next Tab", "Move Tab To New Window", "Merge All Windows"}


def use_light_appearance() -> None:
    """BoardGo has light screens only, so keep the title bar and dialogs light in dark mode too."""
    name = _send(
        _objc.objc_getClass(b"NSString"), "stringWithUTF8String:", b"NSAppearanceNameAqua", takes=(ctypes.c_char_p,)
    )
    light = _send(_objc.objc_getClass(b"NSAppearance"), "appearanceNamed:", name, takes=(ctypes.c_void_p,))
    app = _send(_objc.objc_getClass(b"NSApplication"), "sharedApplication")
    _send(app, "setAppearance:", light, returns=None, takes=(ctypes.c_void_p,))


def translate_system_menus() -> None:
    titles = (  # the first match wins; Tk adds the app's name after Hide and Quit
        ("Services", t("Services")),
        ("Hide Others", t("Hide Others")),
        ("Hide ", t("Hide BoardGo")),
        ("Show All", t("Show All")),
        ("Quit ", t("Quit BoardGo")),
        ("Settings", t("Settings…")),
        ("Preferences", t("Settings…")),
        ("Minimize", t("Minimize")),
        ("Zoom", t("Zoom")),
        ("Bring All to Front", t("Bring All to Front")),
    )
    app = _send(_objc.objc_getClass(b"NSApplication"), "sharedApplication")
    main = _send(app, "mainMenu")
    for m in range(_send(main, "numberOfItems", returns=ctypes.c_long) if main else 0):
        menu = _send(_send(main, "itemAtIndex:", m, takes=(ctypes.c_long,)), "submenu")
        previous = ""
        for i in range(_send(menu, "numberOfItems", returns=ctypes.c_long) if menu else 0):
            item = _send(menu, "itemAtIndex:", i, takes=(ctypes.c_long,))
            title = (_send(_send(item, "title"), "UTF8String", returns=ctypes.c_char_p) or b"").decode()
            if title in _TAB_COMMANDS or (previous == "Merge All Windows" and not title):
                _send(item, "setHidden:", True, returns=None, takes=(ctypes.c_bool,))
            previous = title
            new = next((text for start, text in titles if title.startswith(start)), None)
            if title.endswith(" Help"):  # "<app name> Help"
                new = t("BoardGo Help")
            if new:
                text = _send(
                    _objc.objc_getClass(b"NSString"), "stringWithUTF8String:", new.encode(), takes=(ctypes.c_char_p,)
                )
                _send(item, "setTitle:", text, returns=None, takes=(ctypes.c_void_p,))
