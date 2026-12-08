"""
FoodPlate Vision - File Storage Service

Handles saving uploaded image bytes to disk with UUID-based filenames
and removing files on delete.  Uses settings.UPLOADS_DIR as the root.
"""
from __future__ import annotations

import uuid
from pathlib import Path

from app.config import settings


def save_upload(image_bytes: bytes, extension: str) -> str:
    """
    Persist raw image bytes under backend/storage/uploads/.

    Args:
        image_bytes: The raw file bytes to write.
        extension:   File extension without leading dot, e.g. 'jpg'.

    Returns:
        The stored filename (just the basename, not the full path),
        e.g. '3f8a1c2d-….jpg'.
    """
    stored_filename = f"{uuid.uuid4()}.{extension}"
    dest: Path = settings.UPLOADS_DIR / stored_filename
    dest.write_bytes(image_bytes)
    return stored_filename


def delete_upload(stored_filename: str) -> None:
    """
    Remove a previously stored image from disk.

    Silently succeeds if the file is already gone (idempotent).

    Args:
        stored_filename: The basename returned by save_upload().
    """
    path: Path = settings.UPLOADS_DIR / stored_filename
    try:
        path.unlink()
    except FileNotFoundError:
        pass  # Already deleted; nothing to do


def get_upload_path(stored_filename: str) -> Path:
    """
    Return the absolute Path for a stored upload.

    Args:
        stored_filename: The basename returned by save_upload().

    Returns:
        Absolute Path object (may not exist if file was deleted).
    """
    return settings.UPLOADS_DIR / stored_filename


def extension_for_content_type(content_type: str) -> str:
    """
    Map a validated MIME type to its canonical file extension.

    Args:
        content_type: A MIME type string, e.g. 'image/jpeg'.

    Returns:
        Extension string without dot, e.g. 'jpg'.
    """
    return settings.allowed_content_types.get(content_type, "jpg")
