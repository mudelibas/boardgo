from __future__ import annotations

import tkinter as tk

import customtkinter as ctk

from core.exporter import MAX_WIDTH_PX
from core.i18n import t
from ui.theme import (
    ACCENT,
    ACCENT_SOFT,
    ACCENT_SOFT_BORDER,
    POINTER,
    TEXT_MUTED,
    TEXT_SECONDARY,
    Label,
    ToggleChip,
    font,
    make_entry,
    make_secondary_button,
    section_label,
)

_SURFACE_TRANSPARENT = "transparent"


class FormatPanel(ctk.CTkFrame):
    """Formats and output sizes for the export side panel."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, fg_color=_SURFACE_TRANSPARENT)
        self.grid_columnconfigure(0, weight=1)
        self._raster_sizes: list[int] = [1024]

        # --- Formats ---
        section_label(self, t("Formats")).grid(row=0, column=0, sticky="w", pady=(0, 6))
        chips = ctk.CTkFrame(self, fg_color=_SURFACE_TRANSPARENT)
        chips.grid(row=1, column=0, sticky="w")
        self.ai = ToggleChip(chips, "AI", width=44, height=26, size=11)
        self.eps = ToggleChip(chips, "EPS", width=44, height=26, size=11)
        self.svg = ToggleChip(chips, "SVG", width=44, height=26, size=11)
        self.pdf = ToggleChip(chips, "PDF", width=44, height=26, size=11)
        self.png = ToggleChip(chips, "PNG", width=44, height=26, size=11)
        self.jpg = ToggleChip(chips, "JPG", width=44, height=26, size=11)
        for i, chip in enumerate((self.png, self.jpg, self.svg, self.pdf, self.ai, self.eps)):
            chip.grid(row=0, column=i, padx=(0, 4), sticky="w")

        Label(
            self,
            text=t("PDF is RGB. AI files open in Illustrator as PDFs."),
            text_color=TEXT_MUTED,
            font=font(11),
            justify="left",
            wraplength=310,
            anchor="w",
        ).grid(row=2, column=0, sticky="w", pady=(4, 16))

        # --- PNG / JPG sizes ---
        section_label(self, t("PNG and JPG widths")).grid(row=3, column=0, sticky="w", pady=(0, 6))
        self._chips = ctk.CTkFrame(self, fg_color=_SURFACE_TRANSPARENT)
        self._chips.grid(row=4, column=0, sticky="w")

        add_row = ctk.CTkFrame(self, fg_color=_SURFACE_TRANSPARENT)
        add_row.grid(row=5, column=0, sticky="w", pady=(2, 16))
        self._size_entry = make_entry(add_row, placeholder=t("e.g. 512"), width=96, height=30)
        self._size_entry.pack(side="left")
        self._size_entry.bind("<Return>", lambda _e: self._on_add_size())
        Label(add_row, text="px", text_color=TEXT_SECONDARY, font=font(12)).pack(side="left", padx=(6, 8))
        make_secondary_button(add_row, t("Add width"), width=84, height=30, command=self._on_add_size).pack(side="left")

        # --- SVG / EPS width ---
        vec_row = ctk.CTkFrame(self, fg_color=_SURFACE_TRANSPARENT)
        vec_row.grid(row=6, column=0, sticky="ew", pady=(0, 16))
        vec_row.grid_columnconfigure(0, weight=1)
        section_label(vec_row, t("SVG and EPS width")).grid(row=0, column=0, sticky="w")
        vec_field = ctk.CTkFrame(vec_row, fg_color=_SURFACE_TRANSPARENT)
        vec_field.grid(row=0, column=1, sticky="e")
        self.vector_width = make_entry(vec_field, placeholder="512", width=72, height=30)
        self.vector_width.pack(side="left")
        self.vector_width.insert(0, "512")
        Label(vec_field, text="px", text_color=TEXT_SECONDARY, font=font(12)).pack(side="left", padx=(6, 0))

        # Defaults
        self.png.select()
        self.pdf.select()
        self._render_chips()

    def get_raster_sizes(self) -> list[int]:
        return list(self._raster_sizes)

    def get_vector_width(self) -> int:
        try:
            v = int(self.vector_width.get().strip())
            return min(v, MAX_WIDTH_PX) if v > 0 else 512
        except Exception:
            return 512

    def _on_add_size(self) -> None:
        try:
            v = int(self._size_entry.get().strip())
            if v <= 0:
                raise ValueError
        except Exception:
            return
        v = min(v, MAX_WIDTH_PX)
        if v not in self._raster_sizes:
            self._raster_sizes.append(v)
            self._raster_sizes.sort()
        self._size_entry.delete(0, "end")
        self._render_chips()

    def _remove_size(self, size: int) -> None:
        self._raster_sizes = [s for s in self._raster_sizes if s != size]
        self._render_chips()

    def _render_chips(self) -> None:
        for w in self._chips.winfo_children():
            w.destroy()
        if not self._raster_sizes:
            Label(
                self._chips, text=t("No widths yet. Add one below."), text_color=TEXT_MUTED, font=font(12)
            ).grid(row=0, column=0, sticky="w")
            return
        for i, size in enumerate(self._raster_sizes):
            r, c = divmod(i, 3)
            chip = ctk.CTkFrame(
                self._chips,
                fg_color=ACCENT_SOFT,
                corner_radius=15,
                border_width=1,
                border_color=ACCENT_SOFT_BORDER,
                height=26,
            )
            chip.grid(row=r, column=c, padx=(0, 6), pady=(0, 4), sticky="w")
            Label(chip, text=f"{size}px", text_color=ACCENT, font=font(12, "bold"), height=22).pack(
                side="left", padx=(12, 2), pady=1
            )
            close = Label(chip, text="×", text_color=ACCENT, font=font(14), width=16, height=22, cursor=POINTER)
            close.pack(side="left", padx=(0, 10), pady=1)
            close.bind("<Button-1>", lambda _e, s=size: self._remove_size(s))
