import tkinter as tk
import unittest

from ui.theme import BG, POINTER, SCROLLBAR, ScrollArea

try:
    from ui.app import BoardGoApp

    _app = BoardGoApp()
except tk.TclError:  # no screen, as on the Linux audit runner
    _app = None


@unittest.skipIf(_app is None, "needs a screen")
class InterfaceTest(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        _app.destroy()

    def test_scrollbar_shows_only_when_needed(self):
        area = ScrollArea(_app, fg_color=BG)
        area.grid(row=0, column=0, sticky="nsew")
        box = tk.Frame(area, height=20, width=20)
        box.pack()
        _app.update()
        self.assertEqual(area._scrollbar._button_color, BG)
        box.configure(height=5000)
        _app.update()
        self.assertEqual(area._scrollbar._button_color, SCROLLBAR)
        area.destroy()

    def test_links_and_buttons_share_the_system_pointer(self):
        def cursors(widget):
            yield str(tk.Misc.cget(widget, "cursor")) if "cursor" in tk.Misc.keys(widget) else ""
            for child in widget.winfo_children():
                yield from cursors(child)

        self.assertEqual({c for c in cursors(_app) if "hand" in c}, {POINTER})

    def test_closing_a_page_shows_the_one_below(self):
        def on_top():
            _app.update()
            return _app.tk.splitlist(_app.tk.eval(f"winfo children {_app._container}"))[-1]

        _app.show_screen("upload")
        upload = str(_app._screens["upload"])
        self.assertEqual(on_top(), upload)
        _app.open_settings()
        _app.open_about()
        self.assertEqual(on_top(), str(_app.about_view))
        _app._close_top_view()
        self.assertEqual(on_top(), str(_app.settings_view))
        _app._close_top_view()
        self.assertEqual(on_top(), upload)

    def test_tooltip_has_its_own_colors(self):
        from ui.components.artboard_row import _OsTooltip

        tip = _OsTooltip(_app, "text")
        tip._show()
        label = tip._tip.winfo_children()[0]
        self.assertEqual(label.cget("bg"), "#ffffff")
        tip._hide()
        self.assertIsNone(tip._tip)

    def test_result_replaces_the_progress_bar(self):
        screen = _app._screens["progress"]
        _app.show_screen("progress")
        screen.begin(title="", detail="")
        self.assertTrue(screen._bar.winfo_manager())
        self.assertFalse(screen._done.winfo_manager())
        screen.finish_error("Broken")
        self.assertFalse(screen._bar.winfo_manager())
        self.assertTrue(screen._done.winfo_manager())
