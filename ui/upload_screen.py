from __future__ import annotations

from pathlib import Path
import tkinter as tk
from tkinter import filedialog

import customtkinter as ctk

from core.i18n import t
from core.messages import error_message
from updater.updater import UpdateInfo
from ui.theme import (
    BG,
    BORDER_DASH,
    DANGER,
    POINTER,
    SURFACE,
    TEXT,
    TEXT_MUTED,
    TEXT_SECONDARY,
    Label,
    font,
    load_icon_image,
    make_link,
    make_primary_button,
    wordmark,
)

SUPPORTED = {".ai", ".pdf"}


class UploadScreen(ctk.CTkFrame):
    def __init__(self, parent: tk.Misc, app) -> None:
        super().__init__(parent, corner_radius=0, fg_color=BG)
        self._app = app

        center = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        center.place(relx=0.5, rely=0.47, anchor="center")

        icon = load_icon_image(88)
        if icon is not None:
            Label(center, text="", image=icon).pack(pady=(0, 18))

        wordmark(center, size=30).pack()

        Label(
            center,
            text=t("Turn an Illustrator file into a ready-to-send logo package."),
            text_color=TEXT_SECONDARY,
            font=font(14),
        ).pack(pady=(6, 28))

        # Rounded well with a dashed outline, drawn on a canvas (CTk has no dashed borders).
        self._well = tk.Canvas(center, width=460, height=190, highlightthickness=0, bd=0, bg=BG)
        self._well.pack()
        self._draw_well()

        inner = tk.Frame(self._well, bg=SURFACE, bd=0, highlightthickness=0)
        self._well.create_window(230, 95, window=inner)

        Label(
            inner,
            text=t("Choose an .ai or .pdf file"),
            text_color=TEXT,
            fg_color=SURFACE,
            font=font(15, "bold"),
        ).pack()
        Label(
            inner,
            text=t("Each page or artboard becomes a row you can export."),
            text_color=TEXT_SECONDARY,
            fg_color=SURFACE,
            font=font(12),
        ).pack(pady=(4, 16))
        choose = make_primary_button(inner, t("Choose file"), width=132, height=34, command=self.browse)
        choose.configure(bg_color=SURFACE)
        choose.pack()

        for w in (self._well, inner):
            w.bind("<Button-1>", lambda _e: self.browse())
            w.configure(cursor=POINTER)

        self._error = Label(center, text="", text_color=DANGER, font=font(13))
        self._error.pack(pady=(16, 0))

        foot = ctk.CTkFrame(self, fg_color=BG)
        foot.place(relx=0.5, rely=1.0, y=-18, anchor="s")
        self._update_link = make_link(foot, "", app.open_update, size=12)
        for text, command in ((t("Settings"), app.open_settings), (t("About and legal"), app.open_about)):
            make_link(foot, text, command, color=TEXT_MUTED, size=12).pack(side="left", padx=10)

    def show_update(self, info: UpdateInfo) -> None:
        self._update_link.configure(text=t("BoardGo {version} is available.", version=info.version))
        self._update_link.pack(side="left", padx=10)

    def _draw_well(self) -> None:
        c, w, h, r, p = self._well, 460, 190, 16, 2
        # Filled rounded rectangle
        for x0, y0, x1, y1 in ((p, p + r, w - p, h - p - r), (p + r, p, w - p - r, h - p)):
            c.create_rectangle(x0, y0, x1, y1, fill=SURFACE, outline="")
        for cx, cy in ((p + r, p + r), (w - p - r, p + r), (p + r, h - p - r), (w - p - r, h - p - r)):
            c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=SURFACE, outline="")
        # Dashed outline: straight edges plus corner arcs
        dash = dict(fill=BORDER_DASH, width=1.5, dash=(5, 4))
        c.create_line(p + r, p, w - p - r, p, **dash)
        c.create_line(p + r, h - p, w - p - r, h - p, **dash)
        c.create_line(p, p + r, p, h - p - r, **dash)
        c.create_line(w - p, p + r, w - p, h - p - r, **dash)
        arc = dict(style="arc", outline=BORDER_DASH, width=1.5, dash=(5, 4), extent=90)
        c.create_arc(p, p, p + 2 * r, p + 2 * r, start=90, **arc)
        c.create_arc(w - p - 2 * r, p, w - p, p + 2 * r, start=0, **arc)
        c.create_arc(p, h - p - 2 * r, p + 2 * r, h - p, start=180, **arc)
        c.create_arc(w - p - 2 * r, h - p - 2 * r, w - p, h - p, start=270, **arc)

    def browse(self) -> None:
        path = filedialog.askopenfilename(
            title=t("Choose a file"),
            filetypes=[
                (t("Illustrator or PDF"), "*.ai *.pdf"),
                ("Adobe Illustrator", "*.ai"),
                ("PDF", "*.pdf"),
            ],
        )
        if not path:
            return

        p = Path(path)
        if p.suffix.lower() not in SUPPORTED:
            self._show_error(t("Choose an .ai or .pdf file."))
            return

        try:
            self._app._screens["main"].load_file(p)  # noqa: SLF001
            self._clear_error()
            self._app.show_screen("main")
        except Exception as e:  # noqa: BLE001
            self._show_error(error_message(e))

    def _show_error(self, msg: str) -> None:
        self._error.configure(text=msg)

    def _clear_error(self) -> None:
        self._error.configure(text="")
