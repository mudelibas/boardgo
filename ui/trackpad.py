"""Trackpad scrolling with Tk 9, which sends its own event that CustomTkinter 5 does not handle."""
from __future__ import annotations

import tkinter as tk


def enable_trackpad_scrolling(app: tk.Misc) -> None:
    left_over = 0  # pixels too few to move by one step yet

    def scroll(event) -> None:
        nonlocal left_over
        dy = event.delta & 0xFFFF  # the upper half is the sideways movement
        if dy >= 0x8000:
            dy -= 0x10000
        canvas = event.widget
        while canvas is not None and not (isinstance(canvas, tk.Canvas) and canvas.cget("yscrollcommand")):
            canvas = getattr(canvas, "master", None)
        if canvas is None or not dy or canvas.yview() == (0.0, 1.0):
            return
        step = int(float(canvas.cget("yscrollincrement"))) or 1
        steps, left_over = divmod(left_over - dy, step)
        if steps:
            canvas.yview_scroll(steps, "units")

    try:
        app.bind_all("<TouchpadScroll>", scroll, add="+")
    except tk.TclError:
        pass  # Tk 8 sends trackpad scrolling as <MouseWheel>, which CustomTkinter handles
