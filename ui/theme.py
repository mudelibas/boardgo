from __future__ import annotations

from pathlib import Path
import sys
import tkinter as tk
from typing import Callable

import customtkinter as ctk
from PIL import Image


# --- Design tokens (Gray Mars family look, BoardGo violet accent) ---
BG = "#ffffff"  # window
SURFACE = "#f7f6fb"  # side panel, wells
CARD = "#ffffff"
BORDER = "#e8e6ef"
BORDER_DASH = "#cfcade"
DIVIDER = "#efedf4"

TEXT = "#17151f"
TEXT_SECONDARY = "#6f6b7d"
TEXT_MUTED = "#a19dad"

ACCENT = "#6a4cf5"
ACCENT_HOVER = "#5a3be6"
ACCENT_SOFT = "#f0ecff"
ACCENT_SOFT_BORDER = "#d9d0ff"

INK = "#17151f"  # primary buttons
INK_HOVER = "#2e2a3a"

INPUT_BG = "#ffffff"
INPUT_BORDER = "#e2dfea"
SECONDARY_BTN = "#ffffff"
SECONDARY_BTN_HOVER = "#f4f3f8"
DANGER = "#d92d20"

SCROLLBAR = "#dcd9e6"
SCROLLBAR_HOVER = "#c9c5d6"

RADIUS = 10
PAD = 20
PAD_SM = 12
PAD_LG = 28


def font(size: int = 13, weight: str = "normal") -> ctk.CTkFont:
    return ctk.CTkFont(size=size, weight=weight)


# The system's own link pointer, the same one CustomTkinter puts on its buttons.
POINTER = "pointinghand" if sys.platform == "darwin" else "hand2"

# Tk fits text boxes so tightly that ş, g, p and y lose their tails.
_TEXT_ROOM = 2


class Label(ctk.CTkLabel):
    def __init__(self, parent: tk.Misc, **kwargs) -> None:
        kwargs.setdefault("pady", _TEXT_ROOM)
        super().__init__(parent, **kwargs)


class Button(ctk.CTkButton):
    def _draw(self, no_color_updates: bool = False) -> None:
        super()._draw(no_color_updates)
        if self._text_label is not None:
            self._text_label.configure(pady=_TEXT_ROOM)


class CheckBox(ctk.CTkCheckBox):
    def __init__(self, parent: tk.Misc, **kwargs) -> None:
        super().__init__(parent, **kwargs)
        self._text_label.configure(pady=_TEXT_ROOM)


class ScrollArea(ctk.CTkScrollableFrame):
    """Scrollable frame whose scrollbar shows only when there is something to scroll."""

    def __init__(self, parent: tk.Misc, *, fg_color: str, **kwargs) -> None:
        self._bar_color = ""
        super().__init__(parent, fg_color=fg_color, corner_radius=0, **kwargs)
        self._background = fg_color
        self._parent_canvas.configure(yscrollcommand=self._on_scroll)
        self._on_scroll("0.0", "1.0")

    def _on_scroll(self, first: str, last: str) -> None:
        self._scrollbar.set(first, last)
        # Drawing the scrollbar can run newer scroll events first, so ask for the current position.
        needed = self._parent_canvas.yview() != (0.0, 1.0)
        color = SCROLLBAR if needed else self._background
        if color != self._bar_color:
            self._bar_color = color
            self._scrollbar.configure(button_color=color, button_hover_color=SCROLLBAR_HOVER if needed else color)


def apply_card(widget: ctk.CTkFrame, *, radius: int = RADIUS) -> None:
    widget.configure(
        fg_color=CARD,
        corner_radius=radius,
        border_width=1,
        border_color=BORDER,
    )


def make_entry(parent: tk.Misc, *, placeholder: str = "", height: int = 34, **kwargs) -> ctk.CTkEntry:
    return ctk.CTkEntry(
        parent,
        height=height,
        corner_radius=8,
        fg_color=INPUT_BG,
        border_color=INPUT_BORDER,
        border_width=1,
        text_color=TEXT,
        placeholder_text_color=TEXT_MUTED,
        placeholder_text=placeholder,
        font=font(13),
        **kwargs,
    )


def make_primary_button(parent: tk.Misc, text: str, **kwargs) -> Button:
    return Button(
        parent,
        text=text,
        fg_color=INK,
        hover_color=INK_HOVER,
        text_color="#ffffff",
        text_color_disabled="#bdb9c8",
        corner_radius=8,
        font=font(13, "bold"),
        **kwargs,
    )


def make_secondary_button(parent: tk.Misc, text: str, **kwargs) -> Button:
    kwargs.setdefault("height", 30)
    return Button(
        parent,
        text=text,
        fg_color=SECONDARY_BTN,
        hover_color=SECONDARY_BTN_HOVER,
        text_color=TEXT,
        border_width=1,
        border_color=BORDER,
        corner_radius=8,
        font=font(12),
        **kwargs,
    )


def make_link(
    parent: tk.Misc,
    text: str,
    command: Callable[[], None],
    *,
    color: str = ACCENT,
    size: int = 13,
) -> Label:
    label = Label(
        parent,
        text=text,
        text_color=color,
        font=font(size),
        cursor=POINTER,
    )

    label.bind("<Button-1>", lambda _e: command())
    label.bind("<Enter>", lambda _e: label.configure(text_color=TEXT))
    label.bind("<Leave>", lambda _e: label.configure(text_color=color))
    return label


def section_label(parent: tk.Misc, text: str) -> Label:
    return Label(parent, text=text, text_color=TEXT, font=font(13, "bold"), anchor="w")


class ToggleChip(Button):
    """Pill that toggles on and off. get()/select()/deselect() mirror CTkSwitch."""

    def __init__(
        self, parent: tk.Misc, text: str, *, width: int = 0, height: int = 30, size: int = 12, on_change=None
    ) -> None:
        super().__init__(
            parent,
            text=text,
            width=width or max(52, len(text) * 8 + 24),
            height=height,
            corner_radius=height // 2,
            border_width=1,
            font=font(size, "bold"),
            command=self._toggle,
        )
        self._on = False
        self._on_change = on_change
        self._paint()

    def _paint(self) -> None:
        if self._on:
            self.configure(
                fg_color=ACCENT_SOFT,
                hover_color="#e6e0ff",
                border_color=ACCENT_SOFT_BORDER,
                text_color=ACCENT,
            )
        else:
            self.configure(
                fg_color="#ffffff",
                hover_color=SECONDARY_BTN_HOVER,
                border_color=BORDER,
                text_color=TEXT_SECONDARY,
            )

    def _toggle(self) -> None:
        self._on = not self._on
        self._paint()
        if self._on_change:
            self._on_change()

    def get(self) -> int:
        return 1 if self._on else 0

    def select(self) -> None:
        self._on = True
        self._paint()

    def deselect(self) -> None:
        self._on = False
        self._paint()


def load_icon_image(size: int) -> ctk.CTkImage | None:
    """The app icon as a CTkImage, or None if the asset is missing."""
    path = Path(__file__).resolve().parents[1] / "assets" / "icon.png"
    if not path.exists():
        return None
    img = Image.open(path)
    # The icon carries macOS-grid padding; crop it for inline use.
    inset = round(img.width * 92 / 1024)
    img = img.crop((inset, inset, img.width - inset, img.height - inset))
    return ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))


def wordmark(parent: tk.Misc, size: int = 15) -> ctk.CTkFrame:
    """'Board' in ink and 'Go' in violet, like PikaPDF's two-tone name."""
    box = ctk.CTkFrame(parent, fg_color="transparent")
    Label(box, text="Board", text_color=TEXT, font=font(size, "bold"), padx=0).pack(side="left")
    Label(box, text="Go", text_color=ACCENT, font=font(size, "bold"), padx=0).pack(side="left")
    return box
