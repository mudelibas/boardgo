import tempfile
import unittest
from pathlib import Path
from unittest import mock

import fitz

from core.exporter import ExportSettings, export_package


class EpsExportTests(unittest.TestCase):
    def test_eps_output_is_real_eps(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            src = td / "src.pdf"
            doc = fitz.open()
            page = doc.new_page(width=100, height=50)
            page.draw_rect(fitz.Rect(10, 10, 90, 40), color=(1, 0, 0), fill=(1, 0, 0))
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
                export_svg=False,
                export_ai=False,
                export_eps=True,
                raster_widths=[],
                pdf_modes=[],
            )
            with mock.patch("core.exporter._open_in_file_manager"):
                result = export_package(settings)

            (eps,) = result.written_files
            header = eps.read_bytes()[:200]
            self.assertTrue(header.startswith(b"%!PS-Adobe-3.0 EPSF-3.0"), header[:40])
            self.assertIn(b"%%BoundingBox:", header)


if __name__ == "__main__":
    unittest.main()
