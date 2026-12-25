from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont

import customtkinter as ctk

from core.i18n import t

from ui.theme import (
    ACCENT,
    ACCENT_HOVER,
    BORDER,
    BORDER_DASH,
    CARD,
    DIVIDER,
    TEXT,
    TEXT_SECONDARY,
    CheckBox,
    Label,
    ToggleChip,
    font,
)

_NAME_MAX_PX = 260


class _OsTooltip:
    """Hover tip that appears after a short pause."""

    def __init__(self, widget: tk.Misc, text: str) -> None:
        self._widget = widget
        self._text = text
        self._tip: tk.Toplevel | None = None
        self._timer: str | None = None
        widget.bind("<Enter>", self._wait, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<Button-1>", self._hide, add="+")
        widget.bind("<Destroy>", self._hide, add="+")

    def _wait(self, _event=None) -> None:
        self._hide()
        self._timer = self._widget.after(600, self._show)

    def _show(self) -> None:
        self._timer = None
        if self._tip is not None or not self._text:
            return
        x = self._widget.winfo_rootx() + 12
        y = self._widget.winfo_rooty() + self._widget.winfo_height() + 4
        tip = tk.Toplevel(self._widget)
        tip.wm_overrideredirect(True)
        tip.wm_geometry(f"+{x}+{y}")
        # Without its own colors the tip turns black when the Mac is in dark mode.
        tk.Label(
            tip,
            text=self._text,
            justify="left",
            bg=CARD,
            fg=TEXT,
            font=("", 11),
            padx=8,
            pady=5,
            highlightthickness=1,
            highlightbackground=BORDER,
        ).pack()
        self._tip = tip

    def _hide(self, _event=None) -> None:
        if self._timer is not None:
            self._widget.after_cancel(self._timer)
            self._timer = None
        if self._tip is not None:
            self._tip.destroy()
            self._tip = None


class ArtboardRow(ctk.CTkFrame):
    def __init__(
        self,
        parent: tk.Misc,
        *,
        name: str,
        index: int,
        detail: str = "",
        on_center,
        on_fit,
        on_include=None,
        show_divider: bool = True,
    ) -> None:
        super().__init__(parent, fg_color=CARD, corner_radius=0)

        display = (name or "").strip()
        if display in ("", f"Artboard {index + 1}"):  # the file gives this artboard no name
            display = t("Artboard {number}", number=index + 1)
        self._index_name = display
        self._name_font = tkfont.Font(size=13)

        row = ctk.CTkFrame(self, fg_color=CARD, corner_radius=0, height=52)
        row.pack(fill="x")
        row.pack_propagate(False)

        self._include = CheckBox(
            row,
            text="",
            width=18,
            checkbox_width=18,
            checkbox_height=18,
            corner_radius=5,
            border_width=1,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            border_color=BORDER_DASH,
            checkmark_color="#ffffff",
            command=on_include,
        )
        self._include.pack(side="left", padx=(14, 0))
        self._include.select()

        chips = ctk.CTkFrame(row, fg_color="transparent")
        chips.pack(side="right", padx=(0, 12))
        self._center = ToggleChip(chips, t("Center"), height=24, on_change=on_center)
        self._center.pack(side="left")
        _OsTooltip(self._center, t("Move the content to the middle of the artboard"))
        self._fit = ToggleChip(chips, t("Fit"), height=24, on_change=on_fit)
        self._fit.pack(side="left", padx=(6, 0))
        _OsTooltip(self._fit, t("Crop the artboard to its content"))

        text = ctk.CTkFrame(row, fg_color="transparent")
        text.pack(side="left", fill="x", expand=True, padx=(12, 8))
        Label(
            text,
            text=self._display_text(display),
            anchor="w",
            text_color=TEXT,
            font=font(13, "bold"),
            height=18,
        ).pack(fill="x")
        if detail:
            Label(
                text,
                text=detail,
                anchor="w",
                text_color=TEXT_SECONDARY,
                font=font(11),
                height=14,
            ).pack(fill="x")

        if show_divider:
            ctk.CTkFrame(self, height=1, fg_color=DIVIDER, corner_radius=0).pack(fill="x", side="bottom")

    def _display_text(self, text: str) -> str:
        if self._name_font.measure(text) <= _NAME_MAX_PX:
            return text
        ellipsis = "…"
        lo, hi = 0, len(text)
        while lo < hi:
            mid = (lo + hi) // 2
            if self._name_font.measure(text[:mid].rstrip() + ellipsis) <= _NAME_MAX_PX:
                lo = mid + 1
            else:
                hi = mid
        return text[: max(1, lo - 1)].rstrip() + ellipsis

    def included(self) -> bool:
        return self._include.get() == 1

    def set_included(self, value: bool) -> None:
        if value:
            self._include.select()
        else:
            self._include.deselect()

    @property
    def name(self) -> str:
        return self._index_name

    def set_center_active(self, active: bool) -> None:
        self._center.select() if active else self._center.deselect()

    def set_fit_active(self, active: bool) -> None:
        self._fit.select() if active else self._fit.deselect()
