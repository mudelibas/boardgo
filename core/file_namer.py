from __future__ import annotations

import re
import unicodedata

# Letters that Unicode decomposition does not reduce to ASCII.
_LATIN = {"ı": "i", "İ": "i", "ø": "o", "Ø": "o", "ß": "ss", "æ": "ae", "Æ": "ae", "đ": "d", "Đ": "d", "ł": "l", "Ł": "l"}
_CYRILLIC = dict(
    zip(
        "абвгдеёжзийклмнопрстуфхцчшщъыьэюя",
        "a b v g d e e zh z i y k l m n o p r s t u f kh ts ch sh shch _ y _ e yu ya".replace("_", "").split(" "),
    )
)
_TRANSLITERATE = str.maketrans({**_LATIN, **_CYRILLIC, **{k.upper(): v for k, v in _CYRILLIC.items()}})


MAX_SLUG_LENGTH = 80
# Windows refuses these as file or folder names, whatever the extension.
_WINDOWS_RESERVED = {"con", "prn", "aux", "nul", *(f"{d}{n}" for d in ("com", "lpt") for n in range(1, 10))}


def slugify(name: str) -> str:
    s = unicodedata.normalize("NFKD", name.translate(_TRANSLITERATE))
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.strip().lower()
    s = re.sub(r"[\s_]+", "-", s)
    s = re.sub(r"[^a-z0-9-]+", "", s)
    s = re.sub(r"-{2,}", "-", s)
    s = s.strip("-")[:MAX_SLUG_LENGTH].strip("-")
    if s in _WINDOWS_RESERVED:
        return f"{s}-artboard"
    return s or "artboard"


def unique_stems(names: dict[int, str]) -> dict[int, str]:
    """Slugify each name; append -2, -3, ... so no two stems are equal."""
    out: dict[int, str] = {}
    used: set[str] = set()
    for key, name in names.items():
        base = slugify(name)
        stem, n = base, 2
        while stem in used:
            stem = f"{base}-{n}"
            n += 1
        used.add(stem)
        out[key] = stem
    return out


def pdf_filename(project: str, mode: str) -> str:
    mode = mode.strip().lower()
    if mode not in {"rgb", "cmyk", "pantone"}:
        raise ValueError("invalid_pdf_mode")
    return f"{project}-{mode}.pdf"
