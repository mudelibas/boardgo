"""Build BoardGo's app icon: assets/icon.png (1024), icon.icns, icon.ico.

Flat design: solid violet tile and three solid layers, the same mark as
graymars-studio/public/products/boardgo.svg, drawn on the macOS icon grid.

Run from the project root:  python design/make_icon.py
"""
from io import BytesIO
from pathlib import Path
import shutil
import subprocess
import tempfile

import cairosvg
from PIL import Image

S = 1024
ASSETS = Path(__file__).resolve().parents[1] / "assets"

# The mark on a 40-unit grid (same paths as the website logo).
MARK = """
<g stroke-width="1.4" stroke-linejoin="round">
  <path d="M9 24.5 20 19l11 5.5L20 30z" fill="#b7a8ff" stroke="#b7a8ff"/>
  <path d="M9 20 20 14.5 31 20 20 25.5z" fill="#d6ccff" stroke="#d6ccff"/>
  <path d="M9 15.5 20 10l11 5.5L20 21z" fill="#fff" stroke="#fff"/>
</g>
<path d="M16 15.5 20 13.5l4 2L20 17.5z" fill="#6a4cf5"/>"""


def icon() -> Image.Image:
    # macOS grid: 824px tile centred in 1024 with 185px corner radius.
    scale = 824 / 40
    doc = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{S}" height="{S}" viewBox="0 0 {S} {S}">
      <rect x="100" y="100" width="824" height="824" rx="185" fill="#6a4cf5"/>
      <g transform="translate(100 100) scale({scale})">{MARK}</g></svg>"""
    return Image.open(BytesIO(cairosvg.svg2png(bytestring=doc.encode()))).convert("RGBA")


def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    img = icon()
    img.save(ASSETS / "icon.png")

    # Windows .ico
    img.save(ASSETS / "icon.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])

    # macOS .icns via iconutil
    if shutil.which("iconutil"):
        with tempfile.TemporaryDirectory() as td:
            iconset = Path(td) / "icon.iconset"
            iconset.mkdir()
            for size in (16, 32, 128, 256, 512):
                img.resize((size, size), Image.LANCZOS).save(iconset / f"icon_{size}x{size}.png")
                img.resize((size * 2, size * 2), Image.LANCZOS).save(iconset / f"icon_{size}x{size}@2x.png")
            subprocess.run(["iconutil", "-c", "icns", str(iconset), "-o", str(ASSETS / "icon.icns")], check=True)
    print("icons written to", ASSETS)


if __name__ == "__main__":
    main()
