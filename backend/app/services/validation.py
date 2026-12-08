"""
FoodPlate Vision - Magic-Byte & Extension Validation (Phase 2, Module 3.1)

Provides two lightweight helpers used by the upload and analyze routers to
reject files that are not genuine JPEG / PNG / WebP images before any
expensive pixel-level processing takes place.
"""
from __future__ import annotations

import os


# ---------------------------------------------------------------------------
# Magic-byte signatures
# ---------------------------------------------------------------------------

_JPEG_SIG = b"\xff\xd8\xff"
_PNG_SIG = b"\x89PNG\r\n\x1a\n"
_RIFF_SIG = b"RIFF"
_WEBP_SIG = b"WEBP"


def sniff_image_type(data: bytes) -> str | None:
    """
    Detect the image MIME type from the first few bytes of *data*.

    Returns one of:
        ``"image/jpeg"``  — JPEG  (magic: ``\\xff\\xd8\\xff``)
        ``"image/png"``   — PNG   (magic: ``\\x89PNG\\r\\n\\x1a\\n``)
        ``"image/webp"``  — WebP  (RIFF container with WEBP chunk marker)
        ``None``          — unknown / not a supported image

    Args:
        data: Raw file bytes.  At least 12 bytes are needed to detect WebP;
              fewer bytes will still work for JPEG and PNG checks.
    """
    if data[:3] == _JPEG_SIG:
        return "image/jpeg"
    if data[:8] == _PNG_SIG:
        return "image/png"
    if data[:4] == _RIFF_SIG and data[8:12] == _WEBP_SIG:
        return "image/webp"
    return None


# ---------------------------------------------------------------------------
# Extension allow-list
# ---------------------------------------------------------------------------

_ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}


def allowed_extension(filename: str) -> bool:
    """
    Return ``True`` if the file extension (case-insensitive) is in the
    allow-list: ``{jpg, jpeg, png, webp}``.

    Args:
        filename: Original filename string, e.g. ``"photo.PNG"``.
    """
    ext = os.path.splitext(filename)[1].lstrip(".").lower()
    return ext in _ALLOWED_EXTENSIONS
