from __future__ import annotations

import sys
import tkinter as tk

from core.i18n import t
from core.opener import open_link, open_notices
from ui.mac_menu import translate_system_menus


def build_menu(app) -> None:
    """The menu bar: at the top of the screen on macOS, in the window on Windows."""
    mac = sys.platform == "darwin"
    mod, key = ("Command", "Command") if mac else ("Control", "Ctrl")
    bar = tk.Menu(app)

    if mac:
        apple = tk.Menu(bar, name="apple", tearoff=False)
        apple.add_command(label=t("About BoardGo"), command=app.open_about)
        apple.add_command(label=t("Check for Updates…"), command=app.check_updates)
        apple.add_separator()
        bar.add_cascade(menu=apple)
        app.createcommand("tk::mac::ShowPreferences", app.open_settings)
        app.createcommand("tk::mac::ShowHelp", lambda: open_link("product"))

    file = tk.Menu(bar, tearoff=False)
    file.add_command(label=t("Open…"), accelerator=f"{key}+O", command=app.open_file)
    if not mac:
        file.add_command(label=t("Settings"), accelerator="Ctrl+,", command=app.open_settings)
        file.add_separator()
        file.add_command(label=t("Exit"), command=app.destroy)
        app.bind("<Control-comma>", lambda _e: app.open_settings())
    bar.add_cascade(label=t("File"), menu=file)
    app.bind(f"<{mod}-o>", lambda _e: app.open_file())

    edit = tk.Menu(bar, tearoff=False)
    for label, event, k in (
        (t("Cut"), "<<Cut>>", "X"),
        (t("Copy"), "<<Copy>>", "C"),
        (t("Paste"), "<<Paste>>", "V"),
        (t("Select All"), "<<SelectAll>>", "A"),
    ):
        edit.add_command(label=label, accelerator=f"{key}+{k}", command=lambda e=event: _send(app, e))
    bar.add_cascade(label=t("Edit"), menu=edit)

    if mac:
        bar.add_cascade(label=t("Window"), menu=tk.Menu(bar, name="window", tearoff=False))

    help_menu = tk.Menu(bar, name="help", tearoff=False)
    help_menu.add_command(label=t("BoardGo Website"), command=lambda: open_link("product"))
    help_menu.add_command(label=t("Contact support"), command=lambda: open_link("support"))
    if not mac:
        help_menu.add_command(label=t("Check for updates"), command=app.check_updates)
    help_menu.add_separator()
    help_menu.add_command(label=t("Privacy policy"), command=lambda: open_link("privacy"))
    help_menu.add_command(label=t("Terms"), command=lambda: open_link("terms"))
    help_menu.add_command(label=t("License notices"), command=open_notices)
    help_menu.add_command(label=t("Source code"), command=lambda: open_link("source"))
    if not mac:
        help_menu.add_separator()
        help_menu.add_command(label=t("About BoardGo"), command=app.open_about)
    bar.add_cascade(label=t("Help"), menu=help_menu)

    app.configure(menu=bar)
    if mac:
        app.after_idle(translate_system_menus)


def _send(app, event: str) -> None:
    w = app.focus_get()
    if w is not None:
        w.event_generate(event)
