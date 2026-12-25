from __future__ import annotations

from dataclasses import dataclass
import logging
from pathlib import Path
import re
import zlib

import fitz  # PyMuPDF
import zstandard

log = logging.getLogger(__name__)

# Limits that keep a damaged or hostile file from exhausting memory or freezing the window.
MAX_DECODED_BYTES = 256 * 1024 * 1024
MAX_PAGES = 500
MAX_NAME_LENGTH = 120
_MAX_NAME_SCAN = 4096


@dataclass(frozen=True)
class Artboard:
    index: int
    name: str
    width_pt: float
    height_pt: float


@dataclass(frozen=True)
class ParsedDocument:
    path: Path
    artboards: list[Artboard]
    page_count: int


def parse_document(path: Path) -> ParsedDocument:
    # PyMuPDF can open PDFs and many AI files (PDF-compatible). EPS support varies.
    # For v1 we treat each page as an "artboard".
    try:
        doc = fitz.open(str(path))
    except Exception as e:  # noqa: BLE001 (user-facing error higher up)
        raise ValueError("unsupported_or_corrupt") from e

    try:
        if doc.needs_pass:
            raise ValueError("password_protected")
        if doc.page_count > MAX_PAGES:
            raise ValueError("too_many_pages")
        suffix = path.suffix.lower()
        log.debug(f"Opening {path.name!r} suffix={suffix} pages={doc.page_count}")

        ai_names: list[str] = []
        if suffix in {".ai", ".pdf"}:
            ai_names = _extract_ai_artboard_names(doc)
            log.debug(f"AI/ArtBoards names found ({len(ai_names)}): {ai_names}")

        artboards: list[Artboard] = []
        for i in range(doc.page_count):
            page = doc.load_page(i)
            rect = page.rect
            name, source = _resolve_artboard_name(
                suffix=suffix,
                page_index=i,
                page=page,
                ai_names=ai_names,
            )
            log.debug(f"page {i}: name={name!r} source={source}")
            artboards.append(
                Artboard(
                    index=i,
                    name=_clean_name(name) or _fallback_name(i),
                    width_pt=float(rect.width),
                    height_pt=float(rect.height),
                )
            )
        return ParsedDocument(path=path, artboards=artboards, page_count=doc.page_count)
    finally:
        doc.close()


def _clean_name(name: str) -> str:
    """Names come from the file: drop control characters and cap the length."""
    return "".join(c if c.isprintable() else " " for c in name).strip()[:MAX_NAME_LENGTH].strip()


def _fallback_name(page_index: int) -> str:
    return f"Artboard {page_index + 1}"


def _resolve_artboard_name(
    *,
    suffix: str,
    page_index: int,
    page: fitz.Page,
    ai_names: list[str],
) -> tuple[str, str]:
    # EPS: no artboard names — index only
    if suffix == ".eps":
        return _fallback_name(page_index), "eps-index"

    # Prefer Illustrator private ArtBoards names when present (AI / AI-saved PDF)
    if page_index < len(ai_names):
        candidate = (ai_names[page_index] or "").strip()
        if candidate:
            return candidate, "ai-artboards"

    # PDF page labels (also available on many AI files)
    try:
        label = _decode_pdf_label((page.get_label() or "").strip()).strip()
    except Exception:
        label = ""
    if label:
        return label, "page-label"

    return _fallback_name(page_index), "index-fallback"


def _decode_pdf_label(raw: str) -> str:
    """
    PyMuPDF returns page labels undecoded: as <FEFF...> hex strings or with
    octal escapes such as \\305\\236. Turn those back into text.
    """
    if not raw:
        return raw
    if len(raw) >= 2 and raw[0] == "<" and raw[-1] == ">":
        try:
            data = bytes.fromhex(raw[1:-1])
        except ValueError:
            return raw
    elif re.search(r"\\[0-7]{1,3}", raw):
        data = re.sub(
            rb"\\([0-7]{1,3})",
            lambda m: bytes([int(m.group(1), 8) & 0xFF]),
            raw.encode("latin-1", errors="ignore"),
        )
    else:
        return raw

    if data.startswith(b"\xfe\xff"):
        return data[2:].decode("utf-16-be", errors="replace")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def _extract_ai_artboard_names(doc: fitz.Document) -> list[str]:
    """
    Extract artboard names from Illustrator private data embedded in the PDF.
    Modern AI files store this under PieceInfo → Illustrator → Private → AIPrivateData*.
    """
    try:
        meta_bytes, private_bytes = _collect_ai_private_bytes(doc)
    except Exception as e:  # noqa: BLE001
        log.debug(f"AI private data collect failed: {e}")
        return []

    log.debug(
        f"AI streams: meta={len(meta_bytes)}B private={len(private_bytes)}B"
    )
    if not private_bytes and not meta_bytes:
        log.debug("No AI private data streams found")
        return []

    # Private streams hold ArtboardArray (often zstd-wrapped). Meta is plain comments.
    decoded = _decode_ai_private_payload(private_bytes) if private_bytes else None
    if decoded:
        log.debug(f"Decoded AI private data bytes: {len(decoded)}")
        names = _parse_artboard_names_from_private(decoded)
        if names:
            return names

    if meta_bytes:
        log.debug(f"Trying AIMetaData ({len(meta_bytes)}B)")
        names = _parse_artboard_names_from_private(meta_bytes)
        if names:
            return names

    log.debug("Could not extract artboard names from AI private data")
    return []


def _collect_ai_private_bytes(doc: fitz.Document) -> tuple[bytes, bytes]:
    """
    Collect Illustrator streams.
    Returns (AIMetaData bytes, concatenated AIPrivateDataN bytes).
    """
    meta_chunks: list[bytes] = []
    private_chunks: list[bytes] = []
    seen: set[int] = set()

    def _add_stream(ref: int, kind: str) -> None:
        if ref in seen:
            return
        try:
            if not doc.xref_is_stream(ref):
                return
            data = doc.xref_stream(ref)
        except Exception:
            return
        seen.add(ref)
        if kind == "meta":
            meta_chunks.append(data)
        else:
            private_chunks.append(data)

    for xref in range(1, doc.xref_length()):
        try:
            obj = doc.xref_object(xref) or ""
        except Exception:
            continue

        # Private dictionary referencing AIPrivateData1..N / AIMetaData
        for name, ref_s in re.findall(
            r"/(AIPrivateData\d+|AIMetaData)\s+(\d+)\s+0\s+R", obj
        ):
            kind = "meta" if name == "AIMetaData" else "private"
            _add_stream(int(ref_s), kind)

        # Or the xref itself is a named stream object
        if "AIPrivateData" in obj and doc.xref_is_stream(xref):
            _add_stream(xref, "private")
        elif "AIMetaData" in obj and doc.xref_is_stream(xref):
            _add_stream(xref, "meta")

    return b"".join(meta_chunks), b"".join(private_chunks)


def _decode_ai_private_payload(data: bytes) -> bytes | None:
    """
    AI private payloads may be:
    - plain PostScript text
    - %AI24_ZStandard_Data(<zstd bytes>)
    - zlib/flate-compressed
    """
    if not data:
        return None

    marker = b"%AI24_ZStandard_Data"
    magic = b"\x28\xb5\x2f\xfd"

    # Zstandard-wrapped (Illustrator 24+)
    # The '(' after the marker is also the first byte of the zstd magic.
    if marker in data:
        start = data.find(marker)
        payload = data[start + len(marker) :]
        log.debug(f"Found {marker.decode()} wrapper, payload={len(payload)}B")
        decompressed = _zstd_decompress(payload)
        if decompressed:
            return decompressed
        decompressed = _zstd_decompress(payload.rstrip(b")\r\n"))
        if decompressed:
            return decompressed

    # Raw zstd magic
    idx = data.find(magic)
    if idx >= 0:
        log.debug(f"Found zstd magic at offset {idx}")
        decompressed = _zstd_decompress(data[idx:])
        if decompressed:
            return decompressed

    # Already plain Illustrator private PostScript
    if b"ArtboardArray" in data or b"/UnicodeString (Name)" in data:
        return data

    # zlib
    for wbits in (zlib.MAX_WBITS, -zlib.MAX_WBITS):
        out = _zlib_decompress(data, wbits)
        if out:
            return out

    # Last resort: treat as text as-is
    if b"Artboard" in data or b"UnicodeString" in data:
        return data
    return None


def _zstd_decompress(payload: bytes) -> bytes | None:
    """Decompress the first zstd frame, reading at most MAX_DECODED_BYTES."""
    if not payload:
        return None
    try:
        with zstandard.ZstdDecompressor().stream_reader(payload) as reader:
            return reader.read(MAX_DECODED_BYTES) or None
    except zstandard.ZstdError as e:
        log.debug(f"zstd decompress error: {e}")
        return None


def _zlib_decompress(data: bytes, wbits: int) -> bytes | None:
    d = zlib.decompressobj(wbits)
    try:
        out = d.decompress(data, MAX_DECODED_BYTES)
    except zlib.error:
        return None
    # Half-decoded output means this was not really a zlib stream.
    return out if out and (d.eof or len(out) == MAX_DECODED_BYTES) else None


def _parse_artboard_names_from_private(data: bytes) -> list[str]:
    """
    Parse artboard display names from decoded Illustrator private data.

    Modern AI files store an ArtboardArray of dictionaries with:
      %_(My Name) /UnicodeString (Name) ,
      ...
      %_(uuid) /String (ArtboardUUID) ,
    """
    # Prefer the region that ends at ArtboardArray (names appear just before it)
    marker = data.find(b"(ArtboardArray)")
    if marker < 0:
        marker = data.find(b"ArtboardArray")
    region = data[:marker] if marker >= 0 else data

    names: list[str] = []
    for m in re.finditer(rb"/UnicodeString\s*\(Name\)", region):
        # Only keep names that belong to an artboard entry (UUID nearby)
        window = region[m.end() : m.end() + 500]
        if b"ArtboardUUID" not in window:
            continue
        name = _extract_preceding_paren_string(region, m.start())
        if name is None:
            continue
        name = name.strip()
        if not name:
            continue
        names.append(name)

    if names:
        return names

    # Older AI: %AI5_BeginArtboard ... sometimes followed by a name comment
    legacy: list[str] = []
    for m in re.finditer(
        rb"%AI\d+_BeginArtboard[^\r\n]*[\r\n]+%AI\d+_ArtboardName\s*\((.*?)\)",
        data,
        flags=re.S,
    ):
        try:
            legacy.append(m.group(1).decode("utf-8", errors="replace").strip())
        except Exception:
            continue
    if legacy:
        return [n for n in legacy if n]

    return []


def _extract_preceding_paren_string(buf: bytes, before: int) -> str | None:
    """
    Given a position at `/UnicodeString (Name)`, walk left to extract the
    preceding `%_(....)` or `(....)` string value.
    """
    i = before - 1
    while i >= 0 and buf[i] in b" \t\r\n":
        i -= 1
    if i < 0 or buf[i] != ord(")"):
        return None

    # Walk backwards with simple paren depth (AI names rarely nest)
    depth = 0
    j = i
    stop = max(0, i - _MAX_NAME_SCAN)
    while j >= stop:
        c = buf[j]
        if c == ord(")"):
            depth += 1
        elif c == ord("("):
            depth -= 1
            if depth == 0:
                # optional "%_" prefix before '('
                start = j + 1
                return buf[start:i].decode("utf-8", errors="replace")
        j -= 1
    return None
