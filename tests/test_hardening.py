import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import zlib

import fitz
import zstandard

from core import exporter, parser, profiles
from core.exporter import ExportSettings, export_package
from core.file_namer import slugify
from core.messages import error_message
from updater.updater import check_for_update

NAMES = b"%_(My Logo) /UnicodeString (Name) ,\n%_(1-2) /String (ArtboardUUID) ,\n(ArtboardArray)"


def make_pdf(path, pages=1, size=(200, 100), **save):
    doc = fitz.open()
    for _ in range(pages):
        doc.new_page(width=size[0], height=size[1]).draw_rect(fitz.Rect(20, 20, 80, 60), fill=(1, 0, 0))
    doc.save(str(path), **save)
    doc.close()


def settings(src, out, **kw):
    base = dict(
        source_path=src, output_folder=out, project_name="p", selected_pages=[0], export_png=True,
        export_jpg=False, export_pdf=False, export_svg=False, export_ai=False, export_eps=False,
        raster_widths=[64], pdf_modes=[],
    )
    return ExportSettings(**{**base, **kw})


class ParserLimits(unittest.TestCase):
    def test_zstd_names_are_read(self):
        data = b"%AI24_ZStandard_Data" + zstandard.compress(NAMES) + b")\n"
        self.assertEqual(
            parser._parse_artboard_names_from_private(parser._decode_ai_private_payload(data)), ["My Logo"]
        )

    def test_decompression_is_capped(self):
        bomb = b"\0" * 5_000_000
        with mock.patch.object(parser, "MAX_DECODED_BYTES", 1000):
            self.assertEqual(len(parser._zstd_decompress(zstandard.compress(bomb))), 1000)
            self.assertEqual(len(parser._zlib_decompress(zlib.compress(bomb), zlib.MAX_WBITS)), 1000)

    def test_garbage_is_not_decoded(self):
        self.assertIsNone(parser._zstd_decompress(b"not zstd"))
        self.assertIsNone(parser._zlib_decompress(b"not zlib", zlib.MAX_WBITS))

    def test_names_are_cleaned(self):
        self.assertEqual(parser._clean_name("a\n\x00b"), "a  b")
        self.assertEqual(len(parser._clean_name("x" * 999)), parser.MAX_NAME_LENGTH)

    def test_password_and_page_limit(self):
        with tempfile.TemporaryDirectory() as td:
            locked, long = Path(td) / "locked.pdf", Path(td) / "long.pdf"
            make_pdf(locked, encryption=fitz.PDF_ENCRYPT_AES_256, owner_pw="o", user_pw="u")
            make_pdf(long, pages=3)
            with self.assertRaisesRegex(ValueError, "password_protected"):
                parser.parse_document(locked)
            with mock.patch.object(parser, "MAX_PAGES", 2), self.assertRaisesRegex(ValueError, "too_many_pages"):
                parser.parse_document(long)


class ExportLimits(unittest.TestCase):
    def test_failed_export_cleans_up_and_keeps_other_files(self):
        with tempfile.TemporaryDirectory() as td, mock.patch.object(exporter, "_open_in_file_manager"), \
                mock.patch.object(exporter.traceback, "print_exc"):
            src, out = Path(td) / "a.pdf", Path(td) / "out"
            make_pdf(src)
            (out / "p").mkdir(parents=True)
            (out / "p" / "mine.txt").write_text("keep")
            with self.assertRaisesRegex(ValueError, "image_too_large"):
                export_package(settings(src, out, raster_widths=[64, exporter.MAX_WIDTH_PX + 1]))
            self.assertEqual([p.name for p in out.iterdir()], ["p"])
            self.assertTrue((out / "p" / "mine.txt").exists())

    def test_tall_artboard_is_limited_by_pixels(self):
        with tempfile.TemporaryDirectory() as td, mock.patch.object(exporter.traceback, "print_exc"):
            src = Path(td) / "tall.pdf"
            make_pdf(src, size=(100, 10_000))
            with self.assertRaisesRegex(ValueError, "image_too_large"):
                export_package(settings(src, Path(td) / "out", raster_widths=[8000]))


class NamesSettingsMessages(unittest.TestCase):
    def test_slugs_are_safe_file_names(self):
        self.assertEqual(slugify("../../etc/passwd"), "etcpasswd")
        self.assertEqual(slugify("CON"), "con-artboard")
        self.assertLessEqual(len(slugify("a" * 500)), 80)

    def test_broken_settings_file_is_ignored(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "settings.json"
            with mock.patch.object(profiles, "settings_path", return_value=p):
                p.write_text(json.dumps(["not", "a", "dict"]))
                self.assertEqual(profiles.read_settings(), {})
                self.assertTrue(profiles.get_check_updates_on_launch())
                profiles.set_check_updates_on_launch(False)
                self.assertFalse(profiles.get_check_updates_on_launch())

    def test_messages_never_show_codes(self):
        self.assertIn("password", error_message(ValueError("password_protected")))
        self.assertNotIn("weird_code", error_message(RuntimeError("weird_code")))


class UpdaterLinks(unittest.TestCase):
    def test_only_https_and_github(self):
        r = mock.Mock()
        r.json.return_value = {"tag_name": "v9.0.0", "html_url": "https://evil.example/x"}
        with mock.patch("updater.updater.requests.get", return_value=r) as get:
            self.assertIsNone(check_for_update("https://api.github.com/x", "1.0.0"))
            get.reset_mock()
            self.assertIsNone(check_for_update("http://api.github.com/x", "1.0.0"))
            get.assert_not_called()


if __name__ == "__main__":
    unittest.main()
