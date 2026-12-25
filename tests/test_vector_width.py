import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import fitz

from core.exporter import ExportSettings, export_package


class VectorWidthTests(unittest.TestCase):
    def test_svg_and_eps_use_vector_width(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            src = td / "src.pdf"
            doc = fitz.open()
            page = doc.new_page(width=200, height=100)
            page.draw_rect(fitz.Rect(10, 10, 190, 90), color=(0, 0, 0), fill=(0, 0, 0))
            doc.save(src)
            doc.close()

            settings = ExportSettings(
                source_path=src,
                output_folder=td / "out",
                project_name="logo",
                selected_pages=[0],
                export_png=False,
                export_jpg=False,
                export_pdf=False,
                export_svg=True,
                export_ai=False,
                export_eps=True,
                raster_widths=[],
                pdf_modes=[],
                vector_width=400,
            )
            with mock.patch("core.exporter._open_in_file_manager"):
                result = export_package(settings)

            svg = next(p for p in result.written_files if p.suffix == ".svg").read_text()
            self.assertRegex(svg, r'<svg[^>]*\bwidth="400(pt|px)?"')
            self.assertRegex(svg, r'<svg[^>]*\bheight="200(pt|px)?"')

            eps = next(p for p in result.written_files if p.suffix == ".eps").read_bytes()
            m = re.search(rb"%%BoundingBox: (\d+) (\d+) (\d+) (\d+)", eps)
            self.assertIsNotNone(m)
            # Cairo's BoundingBox covers the ink only: the 180-wide rect on a
            # 200-wide page, scaled to 400px (= 300pt at 96 dpi), is ~270pt.
            w = int(m.group(3)) - int(m.group(1))
            self.assertAlmostEqual(w, 270, delta=4)


if __name__ == "__main__":
    unittest.main()
