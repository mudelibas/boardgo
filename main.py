import sys

from ui.app import BoardGoApp


def self_test() -> None:
    """Open the window and export every format. CI runs this on the finished packages."""
    from pathlib import Path
    import tempfile

    import fitz

    from core import exporter
    from core import i18n
    from core.about import notices_file

    missing = [code for code in i18n.LANGUAGES[1:] if not i18n.load(code)]
    if missing:
        raise SystemExit(f"Translations are missing: {missing}")

    app = BoardGoApp()
    app.open_about()
    app.update()
    _check_scrolling(app)
    app.destroy()

    exporter.open_path = lambda _path: None
    with tempfile.TemporaryDirectory() as td:
        source = Path(td) / "source.pdf"
        with fitz.open() as doc:
            doc.new_page(width=200, height=100).draw_circle((100, 50), 30, fill=(0.4, 0.3, 1))
            doc.save(str(source))
        result = exporter.export_package(
            exporter.ExportSettings(
                source_path=source, output_folder=Path(td) / "out", project_name="test", selected_pages=[0],
                export_png=True, export_jpg=True, export_pdf=True, export_svg=True, export_ai=True,
                export_eps=True, raster_widths=[64], pdf_modes=["rgb"], vector_width=100,
            )
        )
        made = {p.suffix for p in result.written_files or [] if p.stat().st_size > 0}
    if made != {".png", ".jpg", ".pdf", ".svg", ".ai", ".eps"}:
        raise SystemExit(f"Missing formats, got {sorted(made)}")
    if getattr(sys, "frozen", False) and notices_file() is None:
        raise SystemExit("License notices are missing from the package")


def _check_scrolling(app) -> None:
    """The About page is longer than the window: a wheel or trackpad must move it."""
    import tkinter as tk

    page = app.about_view.page
    canvas = page.master
    event = "<TouchpadScroll>" if tk.TkVersion >= 9 else "<MouseWheel>"
    page.focus_force()
    app.update()
    for _ in range(10):
        page.event_generate(event, delta=-20 & 0xFFFF if tk.TkVersion >= 9 else -120)
    app.update()
    if canvas.yview()[0] == 0.0:
        raise SystemExit("The About page does not scroll")


def main() -> None:
    if "--self-test" in sys.argv:
        self_test()
        return
    BoardGoApp().mainloop()


if __name__ == "__main__":
    main()
