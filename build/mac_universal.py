"""
Prepares and checks the universal (Apple Silicon and Intel) macOS build.

  python build/mac_universal.py prepare   add Intel versions to the installed packages and get cairo
  python build/mac_universal.py check     check the finished dist/BoardGo.app

Needs the universal2 Python from python.org. Homebrew's Python and libraries are
for one architecture only. cairo and what it needs come from conda-forge, which
builds them for both; the two versions are joined with lipo.
"""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import sysconfig
import tarfile
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NATIVE = ROOT / "build" / "native"
LIB = NATIVE / "lib"
MIN_MACOS = (11, 0)
ARCHS = {"arm64", "x86_64"}

# library file: ((osx-arm64 build, sha256), (osx-64 build, sha256))
PACKAGES = {
    "libcairo.2.dylib": (
        ("cairo-1.18.6-h659d059_3", "bd5d272ea4134e0901a6a372ceb6abfe732961fd38ffc24eddab8a93121e81a5"),
        ("cairo-1.18.6-h2b6a44a_3", "58f4be7c8c78cbd00f6b142e248f416b1eb91be7cfcf30dbc82fe4489836ce50"),
    ),
    "libpixman-1.0.dylib": (
        ("pixman-0.46.4-h784d473_3", "4779cd57231ce2e96fac643fcbdd4a6f51a57986264545445574e9c4acf526d3"),
        ("pixman-0.46.4-h2fb4741_3", "261a3af8cb2d08d206b6661abcd44ea234afd72cea52fe78ad5262cf26e86065"),
    ),
    "libpng16.16.dylib": (
        ("libpng-1.6.59-hf5e6511_0", "4de4dc4cb7432c328c1eaf4f7cc9c6b48c073eab1e9c6723d4533e6d57e7d595"),
        ("libpng-1.6.59-h4382c61_0", "4576bdf533292672b4aa955a43029343e25dcffaf8048d255b88e66b0860e602"),
    ),
    "libfreetype.6.dylib": (
        ("libfreetype6-2.15.0-h7b907f4_2", "3df4738ba7f25aedfe030263257ed16742209d5eec24c9c5db35f6809d0db458"),
        ("libfreetype6-2.15.0-h7638e2d_2", "f0db57cb183b9332c5be52debca69907100263af7f4ff60ae17953af645e9ec6"),
    ),
    "libfontconfig.1.dylib": (
        ("fontconfig-2.18.4-he47a414_0", "4c2f527e28e0e43d3963f4c702ec386cd29b7b3bbe9d48e9cf125ed0e4ebaf28"),
        ("fontconfig-2.18.4-h0555eca_0", "3da12c657f47e964f66d7613e9affc3bc5d1fb309085f3cc35ffc878dcef653c"),
    ),
    "libexpat.1.dylib": (
        ("libexpat-2.11.0-h367fcd6_0", "d65a925b2a1c9356d37ee9417ff6e03bf31b91dfb0c3dc519ca5948488b17305"),
        ("libexpat-2.11.0-h3332baf_0", "865e6651370587a36e49e9bff35f35c4dd78a094f8482a7705de68d785e76943"),
    ),
    "libz.1.dylib": (
        ("libzlib-1.3.2-hd9a3630_4", "0e4f1c06ab6a229b88e87ae0bb0359303cd6ee0d61e26bdeb93fd63e4c321d6e"),
        ("libzlib-1.3.2-ha1762fc_4", "6251fd09aed83011533d5ad3aa5ea3734a4f6bf930284129bc95c7963cb45e05"),
    ),
    "libintl.8.dylib": (
        ("libintl-1.0-hae62183_1", "50cd23514846dd057c5d3d4f38e29a7948909e51b3b53b99fe4b8a541971edb0"),
        ("libintl-1.0-h98e67c8_0", "aaf099afea3f75bf0946f37a50ca0056f28b05fd92393ad37f8a575914bcc72c"),
    ),
    "libiconv.2.dylib": (
        ("libiconv-1.18-he4c29f2_3", "689a14968267f2f97c07112fca5636e7d756036b9aee969911267c20bd3eea1f"),
        ("libiconv-1.18-h4ae439b_3", "2389e03a58ed0f5e8f2469eb4d4ba80d0af378b38854ae5eee65e5b641244082"),
    ),
    "libbrotlidec.1.dylib": (
        ("libbrotlidec-1.2.1-h5295a6a_1", "52c76b52f9dabe3ef66f146f2abf5c9a42fc119b74885eae7fde269d5194baa6"),
        ("libbrotlidec-1.2.1-h4a2f56c_1", "c09406e933c5f3315a9722f05e98faa4eb297029755016057b17d84acf9b3190"),
    ),
    "libbrotlicommon.1.dylib": (
        ("libbrotlicommon-1.2.1-h1dcdb26_1", "21eb0f62d75c11e4d85b2502eae8978f6f5f918121ac114bb62fb23ed627fcfe"),
        ("libbrotlicommon-1.2.1-he0616a4_1", "89a5276029cbe32d5723cf6707fad6335b0b84715372904b6b252fac4b8c176e"),
    ),
}


def _fetch(subdir: str, build: str, sha256: str) -> bytes:
    url = f"https://conda.anaconda.org/conda-forge/{subdir}/{build}.conda"
    with urllib.request.urlopen(url, timeout=60) as r:  # noqa: S310 (fixed https address)
        data = r.read()
    if hashlib.sha256(data).hexdigest() != sha256:
        raise SystemExit(f"Checksum mismatch: {url}")
    return data


def _tar(package: zipfile.ZipFile, prefix: str) -> tarfile.TarFile:
    import zstandard

    name = next(n for n in package.namelist() if n.startswith(prefix))
    with zstandard.ZstdDecompressor().stream_reader(io.BytesIO(package.read(name))) as r:
        return tarfile.open(fileobj=io.BytesIO(r.read()))


def _library(package: zipfile.ZipFile, name: str) -> bytes:
    tar = _tar(package, "pkg-")
    member = tar.extractfile(f"lib/{name}")  # follows links inside the package
    assert member is not None
    return member.read()


def native_libraries() -> None:
    shutil.rmtree(NATIVE, ignore_errors=True)
    LIB.mkdir(parents=True)
    owners = {}
    for library, (arm, intel) in PACKAGES.items():
        slices = []
        for subdir, (build, sha256) in (("osx-arm64", arm), ("osx-64", intel)):
            package = zipfile.ZipFile(io.BytesIO(_fetch(subdir, build, sha256)))
            part = NATIVE / f"{library}.{subdir}"
            part.write_bytes(_library(package, library))
            slices.append(part)
        subprocess.run(["lipo", "-create", *map(str, slices), "-output", str(LIB / library)], check=True)
        for part in slices:
            part.unlink()

        name, version, _ = arm[0].rsplit("-", 2)
        info = _tar(package, "info-")
        licences = [m for m in info.getmembers() if m.isfile() and m.name.startswith("info/licenses/")]
        text = "\n\n".join(info.extractfile(m).read().decode("utf-8", "replace").strip() for m in licences)
        if text:
            (NATIVE / "licenses").mkdir(exist_ok=True)
            (NATIVE / "licenses" / f"{name}.txt").write_text(text, encoding="utf-8")
        owners[library] = [name, version]
        print(f"{library}: {name} {version}")
    (NATIVE / "owners.json").write_text(json.dumps(owners), encoding="utf-8")


def _is_program(path: Path) -> bool:
    with path.open("rb") as f:
        return f.read(4) in (b"\xca\xfe\xba\xbe", b"\xcf\xfa\xed\xfe")


def _archs(path: Path) -> set[str]:
    return set(subprocess.run(["lipo", "-archs", str(path)], capture_output=True, text=True, check=True).stdout.split())


def universal_packages() -> None:
    """Add the Intel version of each compiled file to the installed arm64 Python packages."""
    site = Path(sysconfig.get_path("platlib"))
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(
            [sys.executable, "-m", "pip", "download", "-q", "--no-deps", "--only-binary", ":all:",
             "--platform", "macosx_11_0_x86_64", "-r", str(ROOT / "requirements.txt"), "-d", td],
            check=True,
        )
        for wheel in Path(td).glob("*_x86_64.whl"):
            files = Path(td) / wheel.stem
            with zipfile.ZipFile(wheel) as z:
                z.extractall(files)
            for intel in files.rglob("*"):
                if not intel.is_file() or not _is_program(intel):
                    continue
                installed = site / intel.relative_to(files)
                if _archs(installed) == {"arm64"}:
                    joined = intel.with_name(f"{intel.name}.joined")
                    subprocess.run(
                        ["lipo", "-create", str(installed), str(intel), "-output", str(joined)], check=True
                    )
                    shutil.copy(joined, installed)
                print(f"{installed.relative_to(site)}: {' '.join(sorted(_archs(installed)))}")


def check(app: Path) -> None:
    """Every program and library must run on both architectures and on the oldest supported macOS."""
    problems, count = [], 0
    for path in app.rglob("*"):
        if path.is_symlink() or not path.is_file():
            continue
        if not _is_program(path):
            continue
        count += 1
        archs = _archs(path)
        if archs != ARCHS:
            problems.append(f"{path.relative_to(app)}: only {' '.join(archs)}")
        loads = subprocess.run(["otool", "-l", str(path)], capture_output=True, text=True, check=True).stdout
        for major, minor in re.findall(r"(?:minos|LC_VERSION_MIN_MACOSX\n\s*cmdsize \d+\n\s*version) (\d+)\.(\d+)", loads):
            if (int(major), int(minor)) > MIN_MACOS:
                problems.append(f"{path.relative_to(app)}: needs macOS {major}.{minor}")
    if problems or not count:
        raise SystemExit("\n".join(problems) or "No programs found")
    print(f"{count} files run on Apple Silicon and Intel, macOS {MIN_MACOS[0]}.{MIN_MACOS[1]} or later")


if __name__ == "__main__":
    if sys.argv[1:] == ["prepare"]:
        universal_packages()
        native_libraries()
    elif sys.argv[1:] == ["check"]:
        check(ROOT / "dist" / "BoardGo.app")
    else:
        raise SystemExit(__doc__)
