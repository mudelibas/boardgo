from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shutil
import traceback
from typing import Callable
import zipfile

import fitz  # PyMuPDF
from PIL import Image

from core.file_namer import pdf_filename, slugify, unique_stems
from core.i18n import t
from core.opener import open_path


MAX_WIDTH_PX = 16_384
MAX_IMAGE_PIXELS = 120_000_000  # about 480 MB in memory while the image is drawn


@dataclass(frozen=True)
class ExportResult:
    output_folder: Path
    files_created: int
    zip_path: Path | None = None
    written_files: list[Path] | None = None


@dataclass(frozen=True)
class ExportSettings:
    source_path: Path
    output_folder: Path
    project_name: str
    selected_pages: list[int]
    export_png: bool
    export_jpg: bool
    export_pdf: bool
    export_svg: bool
    export_ai: bool
    export_eps: bool
    raster_widths: list[int]
    pdf_modes: list[str]  # ["rgb","cmyk","pantone"]
    artboard_names: dict[int, str] | None = None
    adjustments: dict[int, dict[str, bool]] | None = None  # {page: {"center": bool, "fit": bool}}
    vector_width: int | None = None  # SVG/EPS output width in px; None keeps the artboard size


ProgressCb = Callable[[float, str], None]


def export_package(settings: ExportSettings, progress: ProgressCb | None = None) -> ExportResult:
    out_dir: Path | None = None
    try:
        out_base = settings.output_folder.expanduser().resolve()
        if not str(out_base):
            raise ValueError("invalid_output_folder")
        if out_base.exists() and not out_base.is_dir():
            raise ValueError("invalid_output_folder")

        project_slug = slugify(settings.project_name)
        # ProjectName/ folder inside the chosen output folder. If an earlier
        # export already used that name, pick ProjectName-2, -3, ... so old
        # files are never overwritten or mixed into the new ZIP.
        package_name, n = project_slug, 2
        while (out_base / package_name).exists() or (out_base / f"{package_name}.zip").exists():
            package_name = f"{project_slug}-{n}"
            n += 1
        target = out_base / package_name
        target.mkdir(parents=True)
        out_dir = target

        def report(v: float, msg: str) -> None:
            if progress:
                progress(v, msg)

        report(0.02, t("Opening file…"))
        try:
            doc = fitz.open(str(settings.source_path))
        except Exception as e:  # noqa: BLE001
            raise ValueError("unsupported_or_corrupt") from e
        if doc.needs_pass:
            doc.close()
            raise ValueError("password_protected")

        written: list[Path] = []
        total_steps = 0
        if settings.export_png:
            total_steps += len(settings.selected_pages) * len(settings.raster_widths)
        if settings.export_jpg:
            total_steps += len(settings.selected_pages) * len(settings.raster_widths)
        if settings.export_pdf:
            total_steps += len(settings.pdf_modes)
        if settings.export_svg:
            total_steps += len(settings.selected_pages)
        if settings.export_ai:
            total_steps += len(settings.selected_pages)
        if settings.export_eps:
            total_steps += len(settings.selected_pages)
        total_steps += 1  # zip
        done_steps = 0

        def bump(msg: str) -> None:
            nonlocal done_steps
            done_steps += 1
            # keep some headroom for zip finishing
            report(min(0.98, done_steps / max(1, total_steps)), msg)

        multi = len(settings.selected_pages) > 1
        artboard_names = settings.artboard_names or {}
        adjustments = settings.adjustments or {}

        artboard_stems = unique_stems(
            {i: artboard_names.get(i) or f"Artboard {i + 1}" for i in settings.selected_pages}
        )

        try:
            def file_stem(i: int) -> str:
                # Single artboard: projectname
                # Multiple: artboardname-projectname
                if multi:
                    return f"{artboard_stems[i]}-{project_slug}"
                return project_slug

            def vector_path(fmt_folder: str, i: int, ext: str) -> Path:
                folder = out_dir / fmt_folder
                folder.mkdir(parents=True, exist_ok=True)
                return folder / f"{file_stem(i)}.{ext.lower().lstrip('.')}"

            def svg_text_for(page: fitz.Page) -> str:
                if settings.vector_width and page.rect.width:
                    zoom = float(settings.vector_width) / float(page.rect.width)
                    return page.get_svg_image(matrix=fitz.Matrix(zoom, zoom))
                return page.get_svg_image()

            def raster_path(fmt_folder: str, i: int, width_px: int, ext: str) -> Path:
                folder = out_dir / fmt_folder / f"{int(width_px)}px"
                folder.mkdir(parents=True, exist_ok=True)
                out_ext = ext.lower().lstrip(".")
                if out_ext == "jpeg":
                    out_ext = "jpg"
                return folder / f"{file_stem(i)}-{int(width_px)}px.{out_ext}"

            if settings.export_png or settings.export_jpg:
                for page_index in settings.selected_pages:
                    view_doc = _build_page_view(doc, page_index, adjustments.get(page_index, {}))
                    page = view_doc.load_page(0)
                    rect = page.rect

                    for width_px in settings.raster_widths:
                        zoom = float(width_px) / float(rect.width) if rect.width else 1.0
                        if width_px > MAX_WIDTH_PX or width_px * rect.height * zoom > MAX_IMAGE_PIXELS:
                            raise ValueError("image_too_large")
                        matrix = fitz.Matrix(zoom, zoom)
                        pix = page.get_pixmap(matrix=matrix, alpha=True)

                        img = Image.frombytes("RGBA", [pix.width, pix.height], pix.samples)

                        if settings.export_png:
                            out_path = raster_path("PNG", page_index, width_px, "png")
                            img.save(out_path, format="PNG")
                            written.append(out_path)
                            bump(t("Exporting {format}…", format=f"PNG {width_px}px"))

                        if settings.export_jpg:
                            # JPEG: flatten alpha onto white background
                            rgb = Image.new("RGB", img.size, (255, 255, 255))
                            rgb.paste(img, mask=img.split()[-1])
                            out_path = raster_path("JPG", page_index, width_px, "jpg")
                            rgb.save(out_path, format="JPEG", quality=92, optimize=True)
                            written.append(out_path)
                            bump(t("Exporting {format}…", format=f"JPG {width_px}px"))
                    view_doc.close()

            if settings.export_pdf:
                # v1: no real color conversion — each selected mode gets its own
                # identically-contented file with a distinct mode suffix in the name.
                pdf_dir = out_dir / "PDF"
                pdf_dir.mkdir(parents=True, exist_ok=True)

                # Normalize + dedupe while preserving order (rgb / cmyk / pantone).
                seen_modes: set[str] = set()
                pdf_modes: list[str] = []
                for raw in settings.pdf_modes:
                    mode = str(raw or "").strip().lower()
                    if mode not in {"rgb", "cmyk", "pantone"} or mode in seen_modes:
                        continue
                    seen_modes.add(mode)
                    pdf_modes.append(mode)

                if pdf_modes:
                    # Build page content once, then write a separate file per mode.
                    content_doc = fitz.open()
                    try:
                        for page_index in settings.selected_pages:
                            view_doc = _build_page_view(
                                doc, page_index, adjustments.get(page_index, {})
                            )
                            content_doc.insert_pdf(view_doc, from_page=0, to_page=0)
                            view_doc.close()
                        pdf_bytes = content_doc.tobytes()
                    finally:
                        content_doc.close()

                    for mode in pdf_modes:
                        # Always a distinct file: projectname-rgb.pdf, projectname-cmyk.pdf, …
                        out_path = pdf_dir / pdf_filename(project_slug, mode)
                        mode_doc = fitz.open("pdf", pdf_bytes)
                        try:
                            mode_doc.save(out_path)
                        finally:
                            mode_doc.close()
                        written.append(out_path)
                        bump(t("Exporting {format}…", format=f"PDF ({mode.upper()})"))

            if settings.export_svg:
                for page_index in settings.selected_pages:
                    view_doc = _build_page_view(doc, page_index, adjustments.get(page_index, {}))
                    page = view_doc.load_page(0)
                    svg_text = svg_text_for(page)
                    out_path = vector_path("SVG", page_index, "svg")
                    out_path.write_text(svg_text, encoding="utf-8")
                    written.append(out_path)
                    bump(t("Exporting {format}…", format="SVG"))
                    view_doc.close()

            if settings.export_ai:
                # AI export: write PDF-compatible AI by saving a single-page PDF with .ai extension.
                for page_index in settings.selected_pages:
                    view_doc = _build_page_view(doc, page_index, adjustments.get(page_index, {}))
                    out_path = vector_path("AI", page_index, "ai")
                    view_doc.save(out_path)
                    written.append(out_path)
                    bump(t("Exporting {format}…", format="AI"))
                    view_doc.close()

            if settings.export_eps:
                # EPS export: generate SVG then convert to EPS via CairoSVG.
                try:
                    import cairosvg  # type: ignore
                except Exception as e:  # noqa: BLE001
                    raise RuntimeError("eps_requires_cairo") from e

                for page_index in settings.selected_pages:
                    view_doc = _build_page_view(doc, page_index, adjustments.get(page_index, {}))
                    page = view_doc.load_page(0)
                    svg_text = svg_text_for(page)
                    out_path = vector_path("EPS", page_index, "eps")
                    cairosvg.svg2eps(bytestring=svg_text.encode("utf-8"), write_to=str(out_path))
                    written.append(out_path)
                    bump(t("Exporting {format}…", format="EPS"))
                    view_doc.close()

            # Zip sits next to ProjectName/ (not inside it), preserving folder structure.
            report(0.98, t("Creating ZIP…"))
            zip_path = _create_zip(out_dir)

            # Auto-open the ProjectName folder (not the output root).
            _open_in_file_manager(out_dir)

            return ExportResult(
                output_folder=out_dir,
                files_created=len(written),
                zip_path=zip_path,
                written_files=written,
            )
        finally:
            doc.close()
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        # Leave no half-finished package behind. This run created both paths.
        if out_dir is not None:
            shutil.rmtree(out_dir, ignore_errors=True)
            out_dir.with_name(f"{out_dir.name}.zip").unlink(missing_ok=True)
        raise


def _content_bbox(page: fitz.Page) -> fitz.Rect | None:
    # Union of text blocks + drawings; best-effort.
    rects: list[fitz.Rect] = []
    try:
        blocks = page.get_text("blocks")
        for b in blocks:
            if len(b) >= 4:
                r = fitz.Rect(b[0], b[1], b[2], b[3])
                if r.is_empty or r.is_infinite:
                    continue
                rects.append(r)
    except Exception:
        pass

    try:
        drawings = page.get_drawings()
        for d in drawings:
            r = d.get("rect")
            if r:
                rr = fitz.Rect(r)
                if not rr.is_empty and not rr.is_infinite:
                    rects.append(rr)
    except Exception:
        pass

    if not rects:
        return None
    out = rects[0]
    for r in rects[1:]:
        out |= r
    # Clamp to page
    out &= page.rect
    if out.is_empty:
        return None
    return out


def _build_page_view(src_doc: fitz.Document, page_index: int, adj: dict[str, bool]) -> fitz.Document:
    """
    Create a 1-page document representing this artboard with optional adjustments:
    - fit: crop to content bbox
    - center: center content bbox within original page size
    """
    src_page = src_doc.load_page(page_index)
    page_rect = src_page.rect
    bbox = _content_bbox(src_page) or page_rect

    fit = bool(adj.get("fit"))
    center = bool(adj.get("center"))

    out = fitz.open()
    if fit:
        w = float(bbox.width) or float(page_rect.width)
        h = float(bbox.height) or float(page_rect.height)
        dst_page = out.new_page(width=w, height=h)
        dst_page.show_pdf_page(dst_page.rect, src_doc, page_index, clip=bbox)
        return out

    # Not fit: keep original page size
    dst_page = out.new_page(width=float(page_rect.width), height=float(page_rect.height))
    if center and bbox != page_rect:
        w = float(bbox.width)
        h = float(bbox.height)
        x0 = (float(page_rect.width) - w) / 2.0
        y0 = (float(page_rect.height) - h) / 2.0
        target = fitz.Rect(x0, y0, x0 + w, y0 + h)
        dst_page.show_pdf_page(target, src_doc, page_index, clip=bbox)
    else:
        dst_page.show_pdf_page(dst_page.rect, src_doc, page_index)
    return out


def _create_zip(project_dir: Path) -> Path:
    """
    Create ProjectName.zip next to ProjectName/, containing the full folder tree:
      ProjectName/AI/...
      ProjectName/PNG/1024px/...
    """
    parent = project_dir.parent
    zip_path = parent / f"{project_dir.name}.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(project_dir.rglob("*")):
            if f.is_file():
                arcname = f.relative_to(parent).as_posix()
                zf.write(f, arcname=arcname)
    return zip_path


def _open_in_file_manager(path: Path) -> None:
    open_path(path)
