## BoardGo

BoardGo is a free, open-source macOS + Windows desktop tool for graphic designers. It exports brand asset packages from `.ai` and `.pdf` files **without requiring Illustrator to be open**.

Features:
- Parse documents via PyMuPDF (pages treated as artboards; Illustrator artboard names are read when present)
- Per-artboard controls: **Center content** and **Fit artboard**
- Export: PNG, JPG, PDF (RGB), SVG, AI (PDF-compatible), EPS (requires Cairo)
- Update banner (checks the latest GitHub release at launch)

What the vector formats contain:
- **PDF** is exported in RGB. There is no CMYK or Pantone conversion.
- **AI** files are PDF-compatible: they open in Illustrator but carry no Illustrator-native data.
- **EPS** is generated from SVG via CairoSVG.

## Run locally

```bash
python3 -m pip install -r requirements.txt
python3 main.py
```

## Run tests

```bash
python3 -m unittest discover -s tests -t .
```

## Build for macOS

One app for Apple Silicon and Intel. Needs an Apple Silicon Mac and the universal Python 3.12 from [python.org](https://www.python.org/downloads/macos/) (Homebrew's Python covers one processor type only).

```bash
python3 -m pip install -r requirements-build.txt
python3 build/mac_universal.py prepare
python3 build/build.py
python3 build/mac_universal.py check
```

`prepare` adds the Intel versions of the compiled packages and gets cairo for both processors from conda-forge, with pinned checksums. Output: `dist/BoardGo.app`

## Build for Windows

Prereqs:
- Python 3.11+ recommended
- `pip install -r requirements.txt pyinstaller`
- For EPS export in the shipped app, bundle Cairo DLLs:
  - Install Cairo via MSYS2, then set `BOARDGO_CAIRO_BIN` to the MSYS2 `bin` folder (e.g. `C:\msys64\mingw64\bin`)

Build:

```bat
build\build.bat
```

Output:
- `dist\BoardGo.exe` (single file)

## Releases and updates

Pushing a tag such as `v1.0.1` runs `.github/workflows/build.yml`, which checks the dependencies for known vulnerabilities, builds `BoardGo-Mac.dmg` (Apple Silicon and Intel) and `BoardGo-Windows.exe`, and publishes them with their SHA-256 checksums as a GitHub release.

At launch BoardGo checks `https://api.github.com/repos/mudelibas/boardgo/releases/latest`. If the release tag is newer than the local `VERSION` file, it shows a dismissible banner linking to the release page. Users can turn the check off in Settings. Set `BOARDGO_UPDATE_URL` to check somewhere else. Only `https://` download links are accepted.

## Languages

English, Turkish, German, French, Spanish, Italian, Portuguese and Russian. BoardGo follows the computer's language and falls back to English. The English text in the code is the key; the translations are in `locales/`, and the tests check that none is missing. Set `BOARDGO_LANG=de` to try one.

## Environment variables

Copy `.env.example` and set values in your environment:
- `BOARDGO_UPDATE_URL`
- `BOARDGO_CAIRO_BIN` (Windows build helper for EPS)

## Privacy

BoardGo works on files locally and uploads nothing. Its only network request is the update check above. See the [privacy policy](https://www.graymars.studio/legal/privacy).

## License

Copyright (C) 2026 Gray Mars LLC, United States.

BoardGo is licensed under the GNU Affero General Public License v3.0 (see [LICENSE](LICENSE)). It uses [PyMuPDF](https://pymupdf.readthedocs.io/), which is also AGPL-3.0 licensed. Anyone who distributes BoardGo, modified or not, must make its source code available under the same license.

Every package contains `licenses/THIRD-PARTY-NOTICES.txt`, written by `build/notices.py` from the libraries that were bundled.

Adobe and Illustrator are trademarks of Adobe. BoardGo is not affiliated with or endorsed by Adobe.
