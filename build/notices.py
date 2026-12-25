"""
Writes THIRD-PARTY-NOTICES.txt from what PyInstaller actually put in the package:
the Python packages, Python and Tcl/Tk, and the native libraries from conda-forge or MSYS2.
Called by the spec files. The build fails if a licence text cannot be found.
"""
from __future__ import annotations

from importlib import metadata
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import sysconfig

ROOT = Path(__file__).resolve().parents[1]
VENDORED = ROOT / "build" / "licenses"
LICENCE_FILE = re.compile(r"^(licen[cs]e|copying|notice|copyright|ftl|unlicense)", re.I)
RULE = "=" * 80

INTRO = """BoardGo: licences and notices

BoardGo is Copyright (C) 2026 Gray Mars LLC.
It is free software: you can redistribute it and/or modify it under the terms of
the GNU Affero General Public License, version 3, as published by the Free
Software Foundation. It is distributed WITHOUT ANY WARRANTY; without even the
implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

Complete source code, including the scripts that build this package:
https://github.com/mudelibas/boardgo

PyMuPDF and MuPDF are Copyright (C) Artifex Software, Inc., GNU AGPL v3, unmodified.
Source: https://github.com/pymupdf/PyMuPDF and https://mupdf.com/releases
MuPDF includes FreeType, HarfBuzz, libjpeg, OpenJPEG, jbig2dec, Little CMS, zlib,
Gumbo, Brotli and other libraries; their licences are in the MuPDF source under thirdparty/.

CustomTkinter includes the Roboto font, Copyright Google, Apache License 2.0.
The program was packaged with PyInstaller, whose bootloader is covered by the GNU GPL
with an exception that allows packaging programs under any licence.

The native libraries under the GNU LGPL are unmodified. Their source is available from
their projects, and from https://github.com/conda-forge (macOS package) or
https://packages.msys2.org (Windows package).

Portions of this software are copyright The FreeType Project
(https://freetype.org). All rights reserved.
This software is based in part on the work of the Independent JPEG Group.
"""


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _python_packages(module_names: set[str]) -> dict[str, list[Path]]:
    found: dict[str, list[Path]] = {}
    owners = metadata.packages_distributions()
    for top in {m.split(".")[0] for m in module_names}:
        for dist_name in owners.get(top, []):
            dist = metadata.distribution(dist_name)
            files = [
                Path(dist.locate_file(f))
                for f in dist.files or []
                if ".dist-info" in str(f) and LICENCE_FILE.match(Path(str(f)).name)
            ]
            if not files and (VENDORED / f"{_norm(dist_name)}.txt").is_file():
                files = [VENDORED / f"{_norm(dist_name)}.txt"]
            found[f"{dist.metadata['Name']} {dist.version}"] = files
    return found


def _mac_native() -> dict[str, list[Path]]:
    native = ROOT / "build" / "native"
    if sys.platform != "darwin":
        return {}
    owners = json.loads((native / "owners.json").read_text(encoding="utf-8"))
    return {f"{name} {version}": [native / "licenses" / f"{name}.txt"] for name, version in owners.values()}


def _msys2(sources: set[Path]) -> dict[str, list[Path]]:
    found: dict[str, list[Path]] = {}
    for src in sources:
        lowered = [p.lower() for p in src.parts]
        if "msys64" not in lowered:
            continue
        root = Path(*src.parts[: lowered.index("msys64") + 1])
        env = src.parts[lowered.index("msys64") + 1]
        pacman = str(root / "usr" / "bin" / "pacman.exe")
        owner, version = subprocess.run(
            [pacman, "-Qo", f"/{env}/bin/{src.name}"], capture_output=True, text=True, check=True
        ).stdout.split()[-2:]
        listing = subprocess.run([pacman, "-Qlq", owner], capture_output=True, text=True, check=True).stdout
        files = [
            root / line.lstrip("/")
            for line in listing.splitlines()
            if "/share/licenses/" in line and not line.endswith("/")
        ]
        if not files:  # packages that only name a common licence
            info = subprocess.run([pacman, "-Qi", owner], capture_output=True, text=True, check=True).stdout
            out = ROOT / "build" / "build" / "licenses" / f"{owner}.txt"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(
                "\n".join(ln for ln in info.splitlines() if re.match(r"(Name|Version|Description|URL|Licenses)\s*:", ln)),
                encoding="utf-8",
            )
            files = [out]
        found[f"{owner} {version}"] = files
    return found


def _runtime() -> dict[str, list[Path]]:
    stdlib = Path(sysconfig.get_path("stdlib"))
    base = Path(sys.base_prefix)
    py = [p for p in (stdlib / "LICENSE.txt", base / "LICENSE.txt", base / "LICENSE") if p.is_file()][:1]
    return {f"Python {sys.version.split()[0]}": py, "Tcl/Tk": [VENDORED / "tcl-tk.txt"]}


def write_notices(pure, binaries, out: Path) -> Path:
    modules = {name for name, *_ in pure} | {re.split(r"[\\/.]", name)[0] for name, *_ in binaries}
    sources = {Path(src) for _, src, *_ in binaries if src}
    sections = {**_runtime(), **_python_packages(modules), **_mac_native(), **_msys2(sources)}

    missing = [name for name, files in sections.items() if not any(f.is_file() for f in files)]
    if missing:
        raise SystemExit(f"No licence text found for: {', '.join(sorted(missing))}")

    def block(title: str, files: list[Path]) -> str:
        texts = [f.read_text(encoding="utf-8", errors="replace").strip() for f in files if f.is_file()]
        return f"\n\n{RULE}\n{title}\n{RULE}\n\n" + "\n\n".join(dict.fromkeys(texts))

    text = INTRO + "\nIncluded in this package:\n" + "".join(f"  {n}\n" for n in sorted(sections, key=str.lower))
    text += block("GNU Affero General Public License v3 (BoardGo, PyMuPDF, MuPDF)", [ROOT / "LICENSE"])
    text += block("GNU General Public License v3 (referred to by the LGPL v3)", [VENDORED / "GPL-3.0.txt"])
    for name in sorted(sections, key=str.lower):
        text += block(name, sections[name])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text + os.linesep, encoding="utf-8")
    print(f"Wrote {out} with {len(sections)} components")
    return out
