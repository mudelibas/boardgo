from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import tkinter as tk
from tkinter import filedialog

import customtkinter as ctk

from updater.updater import UpdateInfo
from core.exporter import ExportSettings, export_package
from core.i18n import t
from core.messages import error_message
from core.parser import ParsedDocument, parse_document
from core.profiles import (
    get_last_output_folder,
    set_last_output_folder,
)
from ui.components.artboard_row import ArtboardRow
from ui.components.format_panel import FormatPanel
from ui.theme import (
    ACCENT_SOFT,
    BG,
    BORDER,
    CARD,
    DANGER,
    PAD,
    SURFACE,
    TEXT_MUTED,
    TEXT_SECONDARY,
    Label,
    ScrollArea,
    font,
    load_icon_image,
    make_entry,
    make_link,
    make_primary_button,
    make_secondary_button,
    section_label,
    wordmark,
)

SIDE_WIDTH = 350


@dataclass(frozen=True)
class ArtboardItem:
    index: int
    name: str
    detail: str = ""


def _hairline(parent: tk.Misc, *, vertical: bool = False) -> ctk.CTkFrame:
    if vertical:
        return ctk.CTkFrame(parent, width=1, fg_color=BORDER, corner_radius=0)
    return ctk.CTkFrame(parent, height=1, fg_color=BORDER, corner_radius=0)


class MainScreen(ctk.CTkFrame):
    def __init__(self, parent: tk.Misc, app) -> None:
        super().__init__(parent, corner_radius=0, fg_color=BG)
        self._app = app
        self._file_path: Path | None = None
        self._parsed: ParsedDocument | None = None
        self._artboards: list[ArtboardItem] = []
        self._rows: list[ArtboardRow] = []
        self._adjustments: dict[int, dict[str, bool]] = {}
        self._output_folder_value = ""

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        self._build_header()
        self._build_update_banner()
        self._build_body()
        self._build_footer()

        last_output = get_last_output_folder()
        if last_output:
            self._set_output_folder(last_output)

    # ---------- Layout ----------
    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color=BG, corner_radius=0, height=52)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(1, weight=1)
        header.grid_rowconfigure(0, weight=1)

        brand = ctk.CTkFrame(header, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="w", padx=(PAD, 0))
        icon = load_icon_image(24)
        if icon is not None:
            Label(brand, text="", image=icon).pack(side="left", padx=(0, 8))
        wordmark(brand, size=15).pack(side="left")

        file_box = ctk.CTkFrame(header, fg_color="transparent")
        file_box.grid(row=0, column=1, sticky="w", padx=(18, 0))
        self._file_label = Label(file_box, text="", text_color=TEXT_SECONDARY, font=font(13))
        self._file_label.pack(side="left")
        self._change_file_btn = make_secondary_button(
            file_box, t("Change file"), width=92, height=28, command=lambda: self._app.show_screen("upload")
        )
        self._change_file_btn.pack(side="left", padx=(12, 0))
        self._change_file_btn.pack_forget()

        make_secondary_button(header, t("Settings"), width=78, height=28, command=self._app.open_settings).grid(
            row=0, column=2, sticky="e", padx=(0, PAD)
        )

        _hairline(self).grid(row=1, column=0, sticky="ew")

    def _build_update_banner(self) -> None:
        self._update_banner = ctk.CTkFrame(self, corner_radius=0, fg_color=ACCENT_SOFT)
        self._update_banner.grid(row=2, column=0, sticky="ew")
        self._update_banner.grid_columnconfigure(0, weight=1)
        self._update_label = make_link(self._update_banner, "", self._app.open_update, size=12)
        self._update_label.grid(row=0, column=0, sticky="w", padx=PAD, pady=8)
        make_link(self._update_banner, t("Dismiss"), self._dismiss_update_banner, color=TEXT_SECONDARY, size=12).grid(
            row=0, column=1, sticky="e", padx=PAD, pady=8
        )
        self._update_banner.grid_remove()

    def _build_body(self) -> None:
        body = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        body.grid(row=3, column=0, sticky="nsew")
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=1)

        # LEFT: artboard list
        left = ctk.CTkFrame(body, fg_color=BG, corner_radius=0)
        left.grid(row=0, column=0, sticky="nsew", padx=PAD, pady=(18, PAD))
        left.grid_rowconfigure(1, weight=1)
        left.grid_columnconfigure(0, weight=1)

        head = ctk.CTkFrame(left, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        head.grid_columnconfigure(1, weight=1)
        section_label(head, t("Artboards")).grid(row=0, column=0, sticky="w")
        self._count_label = Label(head, text="", text_color=TEXT_MUTED, font=font(12))
        self._count_label.grid(row=0, column=1, sticky="w", padx=(8, 0))
        self._select_link = make_link(head, t("Select none"), self._toggle_select_all, size=12)
        self._select_link.grid(row=0, column=2, sticky="e")

        list_frame = ctk.CTkFrame(left, fg_color=CARD, corner_radius=10, border_width=1, border_color=BORDER)
        list_frame.grid(row=1, column=0, sticky="nsew")
        list_frame.grid_rowconfigure(0, weight=1)
        list_frame.grid_columnconfigure(0, weight=1)
        self._artboard_list = ScrollArea(
            list_frame,
            fg_color=CARD,
        )
        self._artboard_list.grid(row=0, column=0, sticky="nsew", padx=2, pady=4)
        self._artboard_list.grid_columnconfigure(0, weight=1)

        # RIGHT: settings side panel
        _hairline(body, vertical=True).grid(row=0, column=1, sticky="ns")
        side = ScrollArea(
            body,
            width=SIDE_WIDTH,
            fg_color=SURFACE,
        )
        side.grid(row=0, column=2, sticky="ns")
        side.grid_columnconfigure(0, weight=1)
        inner = ctk.CTkFrame(side, fg_color=SURFACE, corner_radius=0)
        inner.grid(row=0, column=0, sticky="ew", padx=(PAD - 4, PAD - 8), pady=(14, 16))
        inner.grid_columnconfigure(0, weight=1)

        section_label(inner, t("Project name")).grid(row=0, column=0, sticky="w", pady=(0, 6))
        self._project_name = make_entry(inner, placeholder=t("e.g. acme-logo"), height=30)
        self._project_name.grid(row=1, column=0, sticky="ew", pady=(0, 16))

        self._format_panel = FormatPanel(inner)
        self._format_panel.grid(row=3, column=0, sticky="ew", pady=(0, 0))

        section_label(inner, t("Save to")).grid(row=4, column=0, sticky="w", pady=(0, 6))
        out_row = ctk.CTkFrame(inner, fg_color="transparent")
        out_row.grid(row=5, column=0, sticky="ew")
        out_row.grid_columnconfigure(0, weight=1)
        self._output_path = Label(
            out_row, text=t("No folder chosen"), text_color=TEXT_SECONDARY, font=font(12), anchor="w"
        )
        self._output_path.grid(row=0, column=0, sticky="ew")
        make_secondary_button(out_row, t("Change"), width=70, height=28, command=self._choose_output_folder).grid(
            row=0, column=1, sticky="e", padx=(8, 0)
        )

    def _build_footer(self) -> None:
        _hairline(self).grid(row=4, column=0, sticky="ew")
        footer = ctk.CTkFrame(self, fg_color=BG, corner_radius=0, height=60)
        footer.grid(row=5, column=0, sticky="ew")
        footer.grid_propagate(False)
        footer.grid_columnconfigure(0, weight=1)
        footer.grid_rowconfigure(0, weight=1)

        self._status = Label(
            footer, text="", text_color=TEXT_SECONDARY, font=font(12), anchor="w", justify="left", wraplength=600
        )
        self._status.grid(row=0, column=0, sticky="ew", padx=PAD)
        self._export = make_primary_button(footer, t("Export package"), width=150, height=36, command=self._start_export)
        self._export.grid(row=0, column=1, sticky="e", padx=PAD)

    # ---------- Helpers ----------
    def _set_status(self, text: str, *, error: bool = False) -> None:
        self._status.configure(text=text, text_color=DANGER if error else TEXT_SECONDARY)

    def _set_header_file(self, path: Path | None) -> None:
        if path is None:
            self._file_label.configure(text="")
            self._change_file_btn.pack_forget()
            return
        self._file_label.configure(text=path.name)
        self._change_file_btn.pack(side="left", padx=(12, 0))

    def _refresh_count(self) -> None:
        total = len(self._rows)
        chosen = sum(1 for r in self._rows if r.included())
        self._count_label.configure(text=t("{chosen} of {total} selected", chosen=chosen, total=total) if total else "")
        self._select_link.configure(text=t("Select none") if chosen == total and total else t("Select all"))

    def _toggle_select_all(self) -> None:
        if not self._rows:
            return
        select = not all(r.included() for r in self._rows)
        for r in self._rows:
            r.set_included(select)
        self._refresh_count()

    # ---------- File loading ----------
    def load_file(self, path: Path) -> None:
        self._file_path = path
        self._set_header_file(path)

        try:
            self._parsed = parse_document(path)
            self._artboards = [
                ArtboardItem(
                    index=a.index,
                    name=(a.name.strip() if a.name and a.name.strip() else f"Artboard {a.index + 1}"),
                    detail=f"{round(a.width_pt)} × {round(a.height_pt)} pt",
                )
                for a in self._parsed.artboards
            ]
            self._adjustments = {a.index: {"center": False, "fit": False} for a in self._parsed.artboards}
            self._render_artboards()
            self._set_status("")
        except Exception as e:  # noqa: BLE001
            self._parsed = None
            self._artboards = []
            self._render_artboards()
            self._set_status(error_message(e), error=True)

        self._project_name.delete(0, "end")
        self._project_name.insert(0, path.stem)
        if not self._output_folder_value:
            self._set_output_folder(str(path.parent))
        set_last_output_folder(self._output_folder_value)

    def _artboard_display_name(self, item: ArtboardItem) -> str:
        name = (item.name or "").strip()
        return name if name else f"Artboard {item.index + 1}"

    def _render_artboards(self) -> None:
        for w in self._artboard_list.winfo_children():
            w.destroy()
        self._rows = []

        if not self._artboards:
            Label(
                self._artboard_list, text=t("No artboards in this file."), text_color=TEXT_MUTED, font=font(13)
            ).grid(row=0, column=0, pady=28)
            self._refresh_count()
            return

        for i, item in enumerate(self._artboards):
            idx = item.index
            row = ArtboardRow(
                self._artboard_list,
                name=item.name,
                index=item.index,
                detail=item.detail,
                on_center=lambda _i=idx: self._toggle_center(_i),
                on_fit=lambda _i=idx: self._toggle_fit(_i),
                on_include=self._refresh_count,
                show_divider=i < len(self._artboards) - 1,
            )
            row.grid(row=i, column=0, sticky="ew")
            adj = self._adjustments.get(idx, {"center": False, "fit": False})
            row.set_center_active(bool(adj.get("center")))
            row.set_fit_active(bool(adj.get("fit")))
            self._rows.append(row)
        self._refresh_count()

    def _toggle_center(self, idx: int) -> None:
        adj = self._adjustments.setdefault(idx, {"center": False, "fit": False})
        adj["center"] = not bool(adj.get("center"))
        for row_i, row in enumerate(self._rows):
            if self._artboards[row_i].index == idx:
                row.set_center_active(adj["center"])
                break

    def _toggle_fit(self, idx: int) -> None:
        adj = self._adjustments.setdefault(idx, {"center": False, "fit": False})
        adj["fit"] = not bool(adj.get("fit"))
        for row_i, row in enumerate(self._rows):
            if self._artboards[row_i].index == idx:
                row.set_fit_active(adj["fit"])
                break

    def _set_output_folder(self, folder: str) -> None:
        self._output_folder_value = folder
        shown = folder.replace(str(Path.home()), "~", 1) if folder else t("No folder chosen")
        self._output_path.configure(text=shown)

    def _choose_output_folder(self) -> None:
        folder = filedialog.askdirectory(title=t("Choose where to save"))
        if not folder:
            return
        self._set_output_folder(folder)
        set_last_output_folder(folder)

    # ---------- Export ----------
    def _start_export(self) -> None:
        if not self._file_path:
            self._set_status(t("Choose a file first."), error=True)
            return
        if not self._parsed or not self._artboards:
            self._set_status(t("This file has no artboards to export."), error=True)
            return

        project = self._project_name.get().strip()
        if not project:
            self._set_status(t("Enter a project name."), error=True)
            return

        if not self._output_folder_value.strip():
            self._set_status(t("Choose where to save the package."), error=True)
            return
        out_folder = Path(self._output_folder_value.strip())
        set_last_output_folder(str(out_folder))

        selected_pages = [self._artboards[i].index for i, row in enumerate(self._rows) if row.included()]
        if not selected_pages:
            self._set_status(t("Select at least one artboard."), error=True)
            return

        fp = self._format_panel
        export_png = fp.png.get() == 1
        export_jpg = fp.jpg.get() == 1
        export_pdf = fp.pdf.get() == 1
        export_svg = fp.svg.get() == 1
        export_ai = fp.ai.get() == 1
        export_eps = fp.eps.get() == 1
        if not any((export_png, export_jpg, export_pdf, export_svg, export_ai, export_eps)):
            self._set_status(t("Pick at least one format."), error=True)
            return
        raster_sizes = fp.get_raster_sizes()
        if (export_png or export_jpg) and not raster_sizes:
            self._set_status(t("Add at least one PNG and JPG width."), error=True)
            return

        settings = ExportSettings(
            source_path=self._file_path,
            output_folder=out_folder,
            project_name=project,
            selected_pages=selected_pages,
            artboard_names={a.index: self._artboard_display_name(a) for a in self._artboards},
            adjustments=self._adjustments,
            export_png=export_png,
            export_jpg=export_jpg,
            export_pdf=export_pdf,
            export_svg=export_svg,
            export_ai=export_ai,
            export_eps=export_eps,
            raster_widths=list(raster_sizes),
            pdf_modes=["rgb"] if export_pdf else [],
            vector_width=fp.get_vector_width(),
        )

        self._set_status("")
        progress_screen = self._app._screens["progress"]  # noqa: SLF001
        progress_screen.begin(title=t("Exporting…"), detail=t("Starting…"))
        self._app.show_screen("progress")
        progress_screen.run_export(settings, export_package)

    # ---------- Updates ----------
    def show_update_banner(self, info: UpdateInfo) -> None:
        self._update_label.configure(text=t("BoardGo {version} is available. Download it", version=info.version))
        self._update_banner.grid()

    def _dismiss_update_banner(self) -> None:
        self._update_banner.grid_remove()
