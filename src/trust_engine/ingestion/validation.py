"""Upload validation: uploaded files are untrusted input (roadmap section 14).

Checks the extension AND the actual content signature, caps size, and
rejects Office files carrying macros. Nothing uploaded is ever executed.
"""
from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass
from pathlib import PurePath

from .. import settings

MEDIA_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".csv": "text/csv",
    ".txt": "text/plain",
}


class ValidationError(ValueError):
    """Raised when an upload is rejected. The message is safe to show the user."""


@dataclass(frozen=True)
class ValidatedFile:
    filename: str
    extension: str
    media_type: str
    data: bytes


def _check_docx(data: bytes) -> None:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            names = set(zf.namelist())
    except zipfile.BadZipFile as exc:
        raise ValidationError("File claims to be .docx but is not a valid Office Open XML package") from exc
    if "word/document.xml" not in names:
        raise ValidationError("File is a zip archive but not a Word document")
    if any(n.lower().endswith("vbaproject.bin") for n in names):
        raise ValidationError("Macro-enabled documents are not accepted")


def _check_text(data: bytes) -> None:
    if b"\x00" in data:
        raise ValidationError("Text file contains binary (NUL) bytes")
    try:
        data.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            data.decode("cp1252")
        except UnicodeDecodeError as exc:
            raise ValidationError("Text file is not valid UTF-8 or Windows-1252") from exc


def validate_upload(filename: str, data: bytes) -> ValidatedFile:
    # Strip any client-supplied directory components.
    safe_name = PurePath(filename.replace("\\", "/")).name.strip()
    if not safe_name:
        raise ValidationError("Missing filename")
    ext = PurePath(safe_name).suffix.lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(settings.ALLOWED_EXTENSIONS))
        raise ValidationError(f"Unsupported file type '{ext or 'none'}'. Allowed: {allowed}")
    if len(data) == 0:
        raise ValidationError("File is empty")
    if len(data) > settings.MAX_UPLOAD_BYTES:
        raise ValidationError(
            f"File is {len(data) / 1_048_576:.1f} MB; limit is {settings.MAX_UPLOAD_BYTES // 1_048_576} MB"
        )

    if ext == ".pdf":
        if not data.lstrip()[:5] == b"%PDF-":
            raise ValidationError("File has a .pdf extension but no PDF signature")
    elif ext == ".docx":
        _check_docx(data)
    else:
        _check_text(data)

    return ValidatedFile(safe_name, ext, MEDIA_TYPES[ext], data)
