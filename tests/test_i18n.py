import ast
import json
from pathlib import Path
import re
import unittest

from core import i18n, messages
from core.about import COUNTRY
from core.file_namer import slugify

ROOT = Path(__file__).resolve().parents[1]


def texts_in_code() -> set[str]:
    found = {COUNTRY, *messages._MESSAGES.values()}
    for folder in ("core", "ui"):
        for path in (ROOT / folder).rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "t":
                    if isinstance(node.args[0], ast.Constant):
                        found.add(node.args[0].value)
    return found


class Translations(unittest.TestCase):
    def test_every_language_has_every_text_with_its_placeholders(self):
        wanted = texts_in_code()
        self.assertGreater(len(wanted), 90)
        for code in i18n.LANGUAGES[1:]:
            table = json.loads((i18n.LOCALES / f"{code}.json").read_text(encoding="utf-8"))
            self.assertEqual(wanted ^ set(table), set(), code)
            for english, text in table.items():
                self.assertTrue(text.strip(), (code, english))
                self.assertEqual(
                    sorted(re.findall(r"{\w+}", english)), sorted(re.findall(r"{\w+}", text)), (code, english)
                )

    def test_picks_the_system_language_or_english(self):
        for system, code in (
            ("tr-TR", "tr"), ("en_US.UTF-8", "en"), ("pt-BR", "pt"), ("ru_RU", "ru"), ("ja-JP", "en"), ("", "en"),
        ):
            self.assertEqual(i18n.pick(system), code)

    def test_cyrillic_names_make_readable_file_names(self):
        self.assertEqual(slugify("Логотип Щит"), "logotip-shchit")
        self.assertEqual(slugify("Объём"), "obem")
