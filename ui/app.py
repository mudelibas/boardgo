from __future__ import annotations

from pathlib import Path
import os
import sys
import threading
import tkinter as tk
import webbrowser

import customtkinter as ctk

from core.profiles import get_check_updates_on_launch
from updater.updater import UpdateInfo, check_for_update, get_current_version
from ui.components.about_view import AboutView
from ui.components.settings_modal import SettingsModal
from ui.menu import build_menu
from ui.upload_screen import UploadScreen
from ui.main_screen import MainScreen
from ui.progress_screen import ProgressScreen
from ui.theme import BG
from ui.trackpad import enable_trackpad_scrolling


class BoardGoApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()

        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        if sys.platform == "darwin":
            from ui.mac_menu import use_light_appearance

            use_light_appearance()

        self.title("BoardGo")
        w, h = 960, 640
        x = max(0, (self.winfo_screenwidth() - w) // 2)
        y = max(0, (self.winfo_screenheight() - h) // 3)
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.minsize(860, 580)
        self.configure(fg_color=BG)

        root = Path(__file__).resolve().parents[1]
        self.current_version = get_current_version(str(root))
        self._icon_image = tk.PhotoImage(file=str(root / "assets" / "icon.png")).subsample(8)
        self.iconphoto(True, self._icon_image)
        self.update_url = os.environ.get(
            "BOARDGO_UPDATE_URL", "https://api.github.com/repos/mudelibas/boardgo/releases/latest"
        )

        self._container = ctk.CTkFrame(self, corner_radius=0, fg_color=BG)
        self._container.grid(row=0, column=0, sticky="nsew")
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self._container.grid_rowconfigure(0, weight=1)
        self._container.grid_columnconfigure(0, weight=1)

        self._screens: dict[str, ctk.CTkFrame] = {}
        self._register_screens()
        self.show_screen("upload")

        self._update: UpdateInfo | None = None
        self.settings_view = SettingsModal(self._container, app=self)
        self.about_view = AboutView(self._container, self.current_version)
        build_menu(self)
        enable_trackpad_scrolling(self)
        self.bind("<Escape>", lambda _e: self._close_top_view())

        if get_check_updates_on_launch():
            self.after(300, self._check_updates_on_launch)

    # ---------- Updates ----------
    def _check_updates_on_launch(self) -> None:
        def run() -> None:
            try:
                info = check_for_update(self.update_url, self.current_version)
            except Exception:  # noqa: BLE001 (offline is fine)
                return
            if info:
                self.after(0, lambda: self.show_update(info))

        threading.Thread(target=run, daemon=True).start()

    def show_update(self, info: UpdateInfo) -> None:
        self._update = info
        self._screens["main"].show_update_banner(info)
        self._screens["upload"].show_update(info)

    def open_update(self) -> None:
        if self._update:
            webbrowser.open(self._update.download_url)

    # ---------- Commands shared by the menus and the screens ----------
    def open_file(self) -> None:
        if self._screens["progress"].running:
            return
        self._screens["upload"].browse()

    def open_settings(self) -> None:
        self.about_view.hide()
        self.settings_view.show()

    def open_about(self) -> None:
        self.about_view.show()

    def check_updates(self) -> None:
        self.open_settings()
        self.settings_view.check_updates()

    def _close_top_view(self) -> None:
        for view in (self.about_view, self.settings_view):
            if view.is_open:
                view.hide()
                return

    # ---------- Screens ----------
    def _register_screens(self) -> None:
        self._screens["upload"] = UploadScreen(self._container, app=self)
        self._screens["main"] = MainScreen(self._container, app=self)
        self._screens["progress"] = ProgressScreen(self._container, app=self)

        for frame in self._screens.values():
            frame.grid(row=0, column=0, sticky="nsew")

    def show_screen(self, name: str) -> None:
        for view in (getattr(self, "about_view", None), getattr(self, "settings_view", None)):
            if view is not None:
                view.hide()
        self._screens[name].tkraise()
