"""Plain-language text for the errors the core raises."""
from __future__ import annotations

from core.i18n import t

_READ = "This file couldn't be read. It may be damaged or saved without PDF content."

_MESSAGES = {
    "unsupported_or_corrupt": _READ,
    "password_protected": "This file is password protected. Save a copy without a password and try again.",
    "too_many_pages": "This file has more than 500 pages. Split it into smaller files and try again.",
    "image_too_large": "That PNG or JPG size is too large for this artboard. Choose a smaller width.",
    "invalid_output_folder": "That folder can't be used. Choose another folder to save to.",
    "eps_requires_cairo": "EPS export isn't available in this copy of BoardGo. Turn off EPS and try again.",
}


def error_message(e: BaseException, default: str = _READ) -> str:
    if isinstance(e, PermissionError):
        return t("BoardGo isn't allowed to save there. Choose another folder and try again.")
    if isinstance(e, MemoryError):
        return t(_MESSAGES["image_too_large"])
    return t(_MESSAGES.get(str(e), default))
