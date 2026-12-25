from __future__ import annotations

import tkinter as tk

import customtkinter as ctk

from core.i18n import t
from ui.theme import (
    BG,
    BORDER,
    PAD,
    TEXT,
    Label,
    font,
    make_secondary_button,
)


class Overlay(ctk.CTkFrame):
    """A full-window page with a title and a Back button, shown above the current screen."""

    def __init__(self, parent: tk.Misc, title: str) -> None:
        super().__init__(parent, fg_color=BG, corner_radius=0)
        self.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.hide()
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(self, fg_color=BG, corner_radius=0, height=52)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_rowconfigure(0, weight=1)
        make_secondary_button(header, t("Back"), width=60, height=28, command=self.hide).grid(
            row=0, column=0, padx=(PAD, 12)
        )
        Label(header, text=title, text_color=TEXT, font=font(15, "bold")).grid(row=0, column=1)
        ctk.CTkFrame(self, height=1, fg_color=BORDER, corner_radius=0).grid(row=1, column=0, sticky="ew")

    def refresh(self) -> None:
        """Update what is shown. Called each time the page opens."""

    def show(self) -> None:
        self.refresh()
        self.is_open = True
        self.lift()

    def hide(self) -> None:
        # Not place_forget(): with Tk 9 on a Mac the closed page would stay on the screen.
        self.is_open = False
        self.lower()
