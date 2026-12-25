from __future__ import annotations

from pathlib import Path
import threading
import tkinter as tk
import traceback
from typing import Callable

import customtkinter as ctk

from core.i18n import t
from core.messages import error_message
from core.opener import open_path
from ui.theme import (
    ACCENT,
    BG,
    BORDER,
    DANGER,
    PAD_LG,
    TEXT,
    TEXT_SECONDARY,
    Label,
    apply_card,
    font,
    make_link,
    make_primary_button,
)


class ProgressScreen(ctk.CTkFrame):
    def __init__(self, parent: tk.Misc, app) -> None:
        super().__init__(parent, corner_radius=0, fg_color=BG)
        self._app = app
        self._output_folder: str | None = None
        self.running = False

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._card = ctk.CTkFrame(self, width=560)
        apply_card(self._card, radius=12)
        self._card.place(relx=0.5, rely=0.5, anchor="center")
        self._card.configure(width=560)

        inner = ctk.CTkFrame(self._card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=PAD_LG, pady=PAD_LG)
        inner.grid_columnconfigure(0, weight=1, minsize=400)

        self._icon = Label(
            inner,
            text="",
            text_color=ACCENT,
            font=font(28),
        )
        self._icon.grid(row=0, column=0, sticky="w", pady=(4, 4))

        self._title = Label(
            inner,
            text=t("Exporting…"),
            text_color=TEXT,
            font=font(22, "bold"),
        )
        self._title.grid(row=1, column=0, sticky="w", pady=(0, 18))

        self._bar = ctk.CTkProgressBar(
            inner,
            height=8,
            corner_radius=4,
            fg_color=BORDER,
            progress_color=ACCENT,
        )
        self._bar.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        self._bar.set(0.0)

        self._percent = Label(
            inner,
            text="0%",
            text_color=TEXT,
            font=font(14, "bold"),
        )
        self._percent.grid(row=3, column=0, sticky="w")

        self._detail = Label(
            inner,
            text="",
            text_color=TEXT_SECONDARY,
            font=font(13),
            wraplength=480,
            justify="left",
            anchor="w",
        )
        self._detail.grid(row=4, column=0, sticky="ew", pady=(6, 8))

        self._folder_link = make_link(inner, "", self._open_folder)
        self._folder_link.grid(row=5, column=0, sticky="w", pady=(0, 22))
        self._folder_link.grid_remove()

        self._done = make_primary_button(
            inner,
            t("Back to artboards"),
            height=44,
            state="disabled",
            command=lambda: self._app.show_screen("main"),
        )
        self._done.grid(row=6, column=0, sticky="ew")

    def begin(self, title: str, detail: str) -> None:
        self._icon.grid_remove()
        self._bar.grid()
        self._percent.grid()
        self._done.grid_remove()
        self._title.configure(text=title or t("Exporting…"))
        self._detail.configure(text=detail)
        self._done.configure(state="disabled", text=t("Back to artboards"))
        self._folder_link.grid_remove()
        self._output_folder = None
        self.set_progress(0.0)
        self._percent.configure(text="0%")

    def set_progress(self, value: float, detail: str | None = None) -> None:
        value = max(0.0, min(1.0, float(value)))
        self._bar.set(value)
        self._percent.configure(text=f"{int(round(value * 100))}%")
        if detail is not None:
            self._detail.configure(text=detail)

    def finish_success(self, *, files_created: int, output_folder: str, zip_path: str | None) -> None:
        self.running = False
        self._output_folder = output_folder
        self._icon.configure(text="✓", text_color=ACCENT)
        one = files_created == 1
        self._title.configure(
            text=t("Done! 1 file exported") if one else t("Done! {count} files exported", count=files_created)
        )
        self._detail.configure(text=t("Saved to:"))
        self._folder_link.configure(text=output_folder.replace(str(Path.home()), "~", 1))
        self._folder_link.grid()
        self._show_result()
        self._done.configure(state="normal", text=t("Back to artboards"))

    def _show_result(self) -> None:
        """The work is over: the result and the button replace the progress bar."""
        self._icon.grid()
        self._bar.grid_remove()
        self._percent.grid_remove()
        self._done.grid()

    def finish_error(self, message: str) -> None:
        self.running = False
        self._icon.configure(text="!", text_color=DANGER)
        self._title.configure(text=t("Export failed"))
        self._detail.configure(text=message)
        self._folder_link.grid_remove()
        self._show_result()
        self._done.configure(state="normal", text=t("Back to artboards"))

    def _open_folder(self) -> None:
        if self._output_folder:
            open_path(self._output_folder)

    def run_export(self, settings, export_fn: Callable[..., object]) -> None:
        self.running = True

        def run() -> None:
            try:
                result = export_fn(
                    settings,
                    progress=lambda v, msg: self.after(0, lambda: self.set_progress(v, msg)),
                )
                self.after(
                    0,
                    lambda: self.finish_success(
                        files_created=getattr(result, "files_created"),
                        output_folder=str(getattr(result, "output_folder")),
                        zip_path=(
                            str(getattr(result, "zip_path"))
                            if getattr(result, "zip_path") is not None
                            else None
                        ),
                    ),
                )
            except Exception as e:  # noqa: BLE001
                traceback.print_exc()
                msg = error_message(e, t("Something went wrong while exporting. Try fewer formats or another folder."))
                self.after(0, lambda: self.finish_error(msg))

        threading.Thread(target=run, daemon=True).start()
