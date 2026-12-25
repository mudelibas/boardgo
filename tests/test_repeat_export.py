import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import fitz

from core.exporter import ExportSettings, export_package


def _settings(src, out, widths):
    return ExportSettings(
        source_path=src,
        output_folder=out,
        project_name="Logo",
        selected_pages=[0],
        export_png=True,
        export_jpg=False,
        export_pdf=False,
        export_svg=False,
        export_ai=False,
        export_eps=False,
        raster_widths=widths,
        pdf_modes=[],
    )


class RepeatExportTests(unittest.TestCase):
    def test_second_export_does_not_mix_in_old_files(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            src = td / "src.pdf"
            doc = fitz.open()
            doc.new_page(width=100, height=100)
            doc.save(src)
            doc.close()
            out = td / "out"

            with mock.patch("core.exporter._open_in_file_manager"):
                first = export_package(_settings(src, out, [64, 128]))
                second = export_package(_settings(src, out, [32]))

            self.assertEqual(first.output_folder.name, "logo")
            self.assertEqual(second.output_folder.name, "logo-2")
            self.assertEqual(second.zip_path.name, "logo-2.zip")
            with zipfile.ZipFile(second.zip_path) as zf:
                self.assertEqual(zf.namelist(), ["logo-2/PNG/32px/logo-32px.png"])
            # The first export is left untouched.
            with zipfile.ZipFile(first.zip_path) as zf:
                self.assertEqual(len(zf.namelist()), 2)


if __name__ == "__main__":
    unittest.main()
