import tempfile
import unittest
from pathlib import Path
from unittest import mock

import fitz

from core.exporter import ExportSettings, export_package
from core.file_namer import slugify, unique_stems


class SlugifyTests(unittest.TestCase):
    def test_turkish_letters_are_transliterated(self):
        self.assertEqual(slugify("Çiçek Pastanesi"), "cicek-pastanesi")
        self.assertEqual(slugify("Şirket Logosu"), "sirket-logosu")
        self.assertEqual(slugify("IŞIK ığdır"), "isik-igdir")
        self.assertEqual(slugify("İSTANBUL Göğüs"), "istanbul-gogus")

    def test_other_latin_accents(self):
        self.assertEqual(slugify("Café Crème"), "cafe-creme")

    def test_non_latin_falls_back(self):
        self.assertEqual(slugify("标志"), "artboard")


class UniqueStemTests(unittest.TestCase):
    def test_duplicates_get_numbered(self):
        stems = unique_stems({0: "Ana Logo", 1: "Ana-Logo", 2: "标志", 3: "图标"})
        self.assertEqual(stems, {0: "ana-logo", 1: "ana-logo-2", 2: "artboard", 3: "artboard-2"})

    def test_suffix_does_not_collide_with_existing_name(self):
        stems = unique_stems({0: "Logo", 1: "Logo-2", 2: "Logo"})
        self.assertEqual(len(set(stems.values())), 3)


class ExportCollisionTests(unittest.TestCase):
    def test_same_named_artboards_do_not_overwrite_each_other(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            src = td / "src.pdf"
            doc = fitz.open()
            for _ in range(2):
                doc.new_page(width=100, height=100)
            doc.save(src)
            doc.close()

            settings = ExportSettings(
                source_path=src,
                output_folder=td / "out",
                project_name="Çiçek",
                selected_pages=[0, 1],
                export_png=True,
                export_jpg=False,
                export_pdf=False,
                export_svg=True,
                export_ai=False,
                export_eps=False,
                raster_widths=[64],
                pdf_modes=[],
                artboard_names={0: "Ana Logo", 1: "Ana-Logo"},
            )
            with mock.patch("core.exporter._open_in_file_manager"):
                result = export_package(settings)

            names = sorted(p.name for p in result.written_files)
            self.assertEqual(
                names,
                [
                    "ana-logo-2-cicek-64px.png",
                    "ana-logo-2-cicek.svg",
                    "ana-logo-cicek-64px.png",
                    "ana-logo-cicek.svg",
                ],
            )
            self.assertEqual(result.output_folder.name, "cicek")


if __name__ == "__main__":
    unittest.main()
