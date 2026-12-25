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


# Written by build/mac_universal.py
NATIVE = ROOT / "build" / "native" / "lib"
if not (NATIVE / "libcairo.2.dylib").is_file():
    raise SystemExit("Run first: python build/mac_universal.py prepare")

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

binaries = [(str(p), ".") for p in sorted(NATIVE.glob("*.dylib"))]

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

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="BoardGo",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch="universal2",
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="BoardGo")

app = BUNDLE(
    coll,
    name="BoardGo.app",
    icon=str(ASSETS / "icon.icns"),
    bundle_identifier="com.graymars.boardgo",
    version=VERSION.read_text().strip(),
    info_plist={
        "NSHighResolutionCapable": True,
        "LSMinimumSystemVersion": "11.0",
        "CFBundleDevelopmentRegion": "en",
        "CFBundleLocalizations": sorted(p.stem for p in (ROOT / "locales").glob("*.json")) + ["en"],
        "LSApplicationCategoryType": "public.app-category.graphics-design",
        "NSHumanReadableCopyright": "© 2026 Gray Mars LLC. GNU AGPL v3.",
    },
)
