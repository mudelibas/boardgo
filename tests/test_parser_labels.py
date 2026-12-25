import unittest

from core.parser import _decode_pdf_label


class PageLabelDecodeTests(unittest.TestCase):
    def test_plain_ascii_is_unchanged(self):
        self.assertEqual(_decode_pdf_label("Ana Logo"), "Ana Logo")

    def test_utf16_hex_string(self):
        raw = "<FEFF" + "Şirket İkon".encode("utf-16-be").hex().upper() + ">"
        self.assertEqual(_decode_pdf_label(raw), "Şirket İkon")

    def test_octal_escaped_utf8(self):
        self.assertEqual(_decode_pdf_label(r"\305\236irket \304\260kon"), "Şirket İkon")

    def test_octal_escaped_utf16(self):
        raw = "".join(f"\\{b:03o}" for b in b"\xfe\xff" + "Çiçek".encode("utf-16-be"))
        self.assertEqual(_decode_pdf_label(raw), "Çiçek")

    def test_already_decoded_unicode_is_unchanged(self):
        self.assertEqual(_decode_pdf_label("Çiçek"), "Çiçek")


if __name__ == "__main__":
    unittest.main()
