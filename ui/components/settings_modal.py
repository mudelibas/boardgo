from __future__ import annotations

from datetime import datetime
import threading
import tkinter as tk

import customtkinter as ctk

from core.i18n import t
from core.opener import open_link
from core.profiles import (
    get_check_updates_on_launch,
    read_settings,
    set_check_updates_on_launch,
    write_settings,
)
from updater.updater import check_for_update
from ui.components.overlay import Overlay
from ui.theme import (
    ACCENT,
    ACCENT_HOVER,
    BG,
    BORDER,
    PAD_LG,
    TEXT,
    TEXT_SECONDARY,
    CheckBox,
    Label,
    font,
    make_link,
    make_secondary_button,
    section_label,
)


class SettingsModal(Overlay):
    def __init__(self, parent: tk.Misc, app) -> None:
        super().__init__(parent, t("Settings"))
        self._app = app
        page = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        page.grid(row=2, column=0, sticky="nw", padx=PAD_LG, pady=PAD_LG)

        section_label(page, t("Updates")).pack(anchor="w")
        self._text(page, t("You have BoardGo {version}.", version=app.current_version)).pack(anchor="w", pady=(2, 10))
        self._auto = CheckBox(
            page,
            text=t("Check for updates when BoardGo starts"),
            text_color=TEXT,
            font=font(13),
            checkbox_width=18,
            checkbox_height=18,
            corner_radius=5,
            border_width=1,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            border_color=BORDER,
            command=lambda: set_check_updates_on_launch(self._auto.get() == 1),
        )
        self._auto.pack(anchor="w")
        self._text(page, t("Asks GitHub for the latest version number. Nothing about your files is sent.")).pack(
            anchor="w", pady=(4, 14)
        )
        row = ctk.CTkFrame(page, fg_color=BG)
        row.pack(anchor="w")
        make_secondary_button(row, t("Check for updates"), width=136, command=self.check_updates).pack(side="left")
        self._status = self._text(row, "")
        self._status.pack(side="left", padx=(12, 0))
        self._download = make_link(row, t("Download"), lambda: self._app.open_update(), size=12)

        ctk.CTkFrame(page, height=1, width=480, fg_color=BORDER, corner_radius=0).pack(anchor="w", pady=22)

        section_label(page, t("About and legal")).pack(anchor="w", pady=(0, 6))
        links = ctk.CTkFrame(page, fg_color=BG)
        links.pack(anchor="w")
        for text, command in (
            (t("About BoardGo"), app.open_about),
            (t("Privacy policy"), lambda: open_link("privacy")),
            (t("Terms"), lambda: open_link("terms")),
            (t("Contact support"), lambda: open_link("support")),
        ):
            make_link(links, text, command, size=13).pack(side="left", padx=(0, 20))

    @staticmethod
    def _text(parent: tk.Misc, text: str) -> Label:
        return Label(parent, text=text, text_color=TEXT_SECONDARY, font=font(12), anchor="w", height=20)

    def refresh(self) -> None:
        if get_check_updates_on_launch():
            self._auto.select()
        else:
            self._auto.deselect()
        last = read_settings().get("last_update_check")
        self._set_status(t("Last checked: {date}", date=last) if last else "")

    def _set_status(self, text: str, *, download: bool = False) -> None:
        self._status.configure(text=text)
        if download:
            self._download.pack(side="left", padx=(8, 0))
        else:
            self._download.pack_forget()

    def check_updates(self) -> None:
        self._set_status(t("Checking…"))

        def run() -> None:
            try:
                info = check_for_update(self._app.update_url, self._app.current_version)
            except Exception:  # noqa: BLE001
                self.after(0, lambda: self._set_status(t("Couldn't check. Check your connection and try again.")))
                return
            self.after(0, lambda: self._checked(info))

        threading.Thread(target=run, daemon=True).start()

    def _checked(self, info) -> None:
        s = read_settings()
        s["last_update_check"] = datetime.now().strftime("%Y-%m-%d %H:%M")
        write_settings(s)
        if info:
            self._app.show_update(info)
            self._set_status(t("BoardGo {version} is available.", version=info.version), download=True)
        else:
            self._set_status(t("You have the latest version."))
