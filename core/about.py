"""Publisher details, links and licence information shown in the app."""
from __future__ import annotations

from pathlib import Path

COMPANY = "Gray Mars LLC"
COUNTRY = "United States"
COPYRIGHT = "© 2026 Gray Mars LLC"

_SITE = "https://www.graymars.studio"
SOURCE = "https://github.com/mudelibas/boardgo"

# The only pages the menus and the About screen open.
LINKS = {
    "website": _SITE,
    "product": f"{_SITE}/products/boardgo",
    "support": f"{_SITE}/contact",
    "privacy": f"{_SITE}/legal/privacy",
    "terms": f"{_SITE}/legal/terms",
    "source": SOURCE,
    "license": f"{SOURCE}/blob/main/LICENSE",
}

COMPONENTS = (
    ("PyMuPDF and MuPDF", "AGPL-3.0"),
    ("CairoSVG", "LGPL-3.0"),
    ("cairo", "LGPL-2.1 or MPL-1.1"),
    ("Pillow", "MIT-CMU"),
    ("CustomTkinter", "MIT"),
    ("Python", "PSF-2.0"),
    ("Tcl/Tk", "TCL"),
    ("Requests", "Apache-2.0"),
    ("Zstandard", "BSD-3-Clause"),
)


def notices_file() -> Path | None:
    """Licence notices of everything in the package. Written by the build."""
    p = Path(__file__).resolve().parents[1] / "licenses" / "THIRD-PARTY-NOTICES.txt"
    return p if p.is_file() else None
