from __future__ import annotations

import tkinter as tk

import customtkinter as ctk

from core.about import COMPANY, COMPONENTS, COPYRIGHT, COUNTRY
from core.i18n import t
from core.opener import open_link, open_notices
from ui.components.overlay import Overlay
from ui.theme import (
    BG,
    BORDER,
    PAD,
    PAD_LG,
    SURFACE,
    TEXT,
    TEXT_MUTED,
    TEXT_SECONDARY,
    Label,
    ScrollArea,
    font,
    load_icon_image,
    make_link,
    section_label,
    wordmark,
)

_SIDE = 270
_TEXT_WIDTH = 480


class AboutView(Overlay):
    """Who publishes BoardGo, under which license, and what it does with data."""

    def __init__(self, parent: tk.Misc, version: str) -> None:
        super().__init__(parent, t("About BoardGo"))
        body = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        body.grid(row=2, column=0, sticky="nsew")
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)
        self._build_identity(body, version)
        self._build_legal(body)

    def _build_identity(self, body: tk.Misc, version: str) -> None:
        side = ctk.CTkFrame(body, fg_color=SURFACE, corner_radius=0, width=_SIDE)
        side.grid(row=0, column=0, sticky="ns")
        side.pack_propagate(False)
        ctk.CTkFrame(body, width=1, fg_color=BORDER, corner_radius=0).grid(row=0, column=0, sticky="nse")

        icon = load_icon_image(64)
        if icon is not None:
            Label(side, text="", image=icon).pack(anchor="w", padx=PAD_LG, pady=(PAD_LG, 12))
        wordmark(side, size=22).pack(anchor="w", padx=PAD_LG)
        self._line(side, t("Version {version}", version=version), TEXT_SECONDARY).pack(anchor="w", padx=PAD_LG, pady=(0, 18))

        self._line(side, t("Publisher"), TEXT_MUTED).pack(anchor="w", padx=PAD_LG)
        self._line(side, COMPANY, TEXT).pack(anchor="w", padx=PAD_LG)
        self._line(side, t(COUNTRY), TEXT).pack(anchor="w", padx=PAD_LG, pady=(0, 10))
        self._line(side, t("Contact"), TEXT_MUTED).pack(anchor="w", padx=PAD_LG)
        make_link(side, "graymars.studio", lambda: open_link("website"), size=12).pack(anchor="w", padx=PAD_LG)
        make_link(side, t("Contact support"), lambda: open_link("support"), size=12).pack(anchor="w", padx=PAD_LG)

        self._line(side, COPYRIGHT, TEXT_MUTED).pack(side="bottom", anchor="w", padx=PAD_LG, pady=PAD)

    def _build_legal(self, body: tk.Misc) -> None:
        page = ScrollArea(body, fg_color=BG)
        self.page = page
        page.grid(row=0, column=1, sticky="nsew", padx=(PAD_LG, 0), pady=(PAD, 0))

        self._section(
            page,
            t("License"),
            t(
                "BoardGo is free software under the GNU Affero General Public License, version 3. You may use, "
                "share and change it under that license."
            ),
            t(
                "It comes with absolutely no warranty, to the extent the law allows. Check exported files before "
                "you send them to a client or to print."
            ),
            links=((t("Read the license"), "license"), (t("Source code"), "source"), (t("Terms"), "terms")),
        )
        self._section(
            page,
            t("Privacy"),
            t(
                "Your files are opened and exported on this computer. They are never uploaded, and BoardGo has no "
                "accounts, ads or usage tracking."
            ),
            t(
                "When it starts, BoardGo asks GitHub whether a newer version exists. GitHub receives your IP "
                "address. You can turn this off in Settings. Your last save folder and settings stay on this "
                "computer."
            ),
            links=((t("Privacy policy"), "privacy"),),
        )
        self._section(page, t("Open-source software"), t("BoardGo is built with these projects, among others:"))
        table = ctk.CTkFrame(page, fg_color=BG)
        table.pack(anchor="w", pady=(2, 6))
        for r, (name, license) in enumerate(COMPONENTS):
            self._line(table, name, TEXT).grid(row=r, column=0, sticky="w", padx=(0, 32))
            self._line(table, license, TEXT_SECONDARY).grid(row=r, column=1, sticky="w")
        make_link(page, t("Open all license notices"), open_notices, size=12).pack(anchor="w", pady=(0, 18))
        self._section(
            page,
            t("Trademarks"),
            t(
                "Adobe and Illustrator are trademarks of Adobe. BoardGo is an independent product and is not "
                "affiliated with or endorsed by Adobe."
            ),
        )

    def _section(self, page: tk.Misc, title: str, *paragraphs: str, links=()) -> None:
        section_label(page, title).pack(anchor="w")
        for text in paragraphs:
            self._line(page, text, TEXT_SECONDARY, width=_TEXT_WIDTH).pack(anchor="w", pady=(2, 4))
        if links:
            row = ctk.CTkFrame(page, fg_color=BG)
            row.pack(anchor="w")
            for text, name in links:
                make_link(row, text, lambda n=name: open_link(n), size=12).pack(side="left", padx=(0, 18))
        ctk.CTkFrame(page, height=12, width=1, fg_color=BG).pack()

    @staticmethod
    def _line(parent: tk.Misc, text: str, color: str, width: int = _SIDE - 2 * PAD_LG) -> Label:
        return Label(
            parent, text=text, text_color=color, font=font(12), wraplength=width, justify="left", anchor="w", height=20
        )
