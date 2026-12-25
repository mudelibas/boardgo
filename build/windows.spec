# -*- mode: python ; coding: utf-8 -*-

from __future__ import annotations

import os
from pathlib import Path
import sys

from PyInstaller.utils.hooks import collect_submodules, collect_data_files


ROOT = Path(SPECPATH).resolve().parent
sys.path.insert(0, str(ROOT / "build"))
from notices import write_notices  # noqa: E402

ASSETS = ROOT / "assets"
VERSION = ROOT / "VERSION"

block_cipher = None


def _maybe_add_cairo_binaries():
    """
    CairoSVG/cairocffi needs cairo DLLs on Windows. If they exist in a known
    location (e.g. installed with GTK or MSYS2), bundle them.
    You can also point BOARDGO_CAIRO_BIN to a folder containing the DLLs.
    """
    bins = []
    base = os.environ.get("BOARDGO_CAIRO_BIN")
    candidates = []
    if base:
        candidates.append(Path(base))
    # Common MSYS2 install locations
    candidates += [
        Path("C:/msys64/mingw64/bin"),
        Path("C:/msys64/ucrt64/bin"),
    ]
    names = [
        "libcairo-2.dll",
        "libpixman-1-0.dll",
        "libpng16-16.dll",
        "zlib1.dll",
        "libfreetype-6.dll",
        "libfontconfig-1.dll",
        "libglib-2.0-0.dll",
        "libintl-8.dll",
    ]
    for base in candidates:
        if not base.exists():
            continue
        for n in names:
            p = base / n
            if p.exists():
                bins.append((str(p), "."))
    return bins


hiddenimports = (
    collect_submodules("customtkinter")
    + collect_submodules("fitz")
    + collect_submodules("PIL")
    + collect_submodules("cairosvg")
    + collect_submodules("cairocffi")
)

datas = []
datas += collect_data_files("customtkinter", include_py_files=False)
datas += [(str(VERSION), ".")]
datas += [(str(ASSETS / "icon.png"), "assets")]
datas += [(str(ROOT / "locales"), "locales")]

binaries = []
binaries += _maybe_add_cairo_binaries()

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[str(ROOT / "build" / "rthook_cairo.py")],
    excludes=[],
    noarchive=False,
)

notices = write_notices(a.pure, a.binaries, ROOT / "build" / "build" / "THIRD-PARTY-NOTICES.txt")
a.datas += [
    ("licenses/THIRD-PARTY-NOTICES.txt", str(notices), "DATA"),
    ("licenses/LICENSE.txt", str(ROOT / "LICENSE"), "DATA"),
]

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

from PyInstaller.utils.win32.versioninfo import (  # noqa: E402
    FixedFileInfo,
    StringFileInfo,
    StringStruct,
    StringTable,
    VarFileInfo,
    VarStruct,
    VSVersionInfo,
)

version = VERSION.read_text().strip()
numbers = tuple(int(n) for n in version.split(".")) + (0,)
version_info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=numbers, prodvers=numbers),
    kids=[
        StringFileInfo([StringTable("040904B0", [
            StringStruct("CompanyName", "Gray Mars LLC"),
            StringStruct("FileDescription", "BoardGo"),
            StringStruct("FileVersion", version),
            StringStruct("LegalCopyright", "© 2026 Gray Mars LLC. GNU AGPL v3."),
            StringStruct("OriginalFilename", "BoardGo-Windows.exe"),
            StringStruct("ProductName", "BoardGo"),
            StringStruct("ProductVersion", version),
        ])]),
        VarFileInfo([VarStruct("Translation", [1033, 1200])]),
    ],
)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="BoardGo",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,  # no console window
    disable_windowed_traceback=False,
    icon=str(ASSETS / "icon.ico"),
    version=version_info,
)
