from __future__ import annotations

import re
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

from app.core.config import settings
from app.core.security import sha256_bytes

ALLOWED_EXTENSIONS = {".pdf", ".xlsx", ".xls", ".csv", ".png", ".jpg", ".jpeg"}
ALLOWED_MIMES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.ms-excel",
    "text/csv",
    "application/csv",
    "image/png",
    "image/jpeg",
    "application/octet-stream",
}


def sanitize_filename(name: str) -> str:
    clean = Path(name or "document.pdf").name
    clean = re.sub(r"[^A-Za-z0-9._-]", "_", clean)
    return clean[:180] or "document.pdf"


async def save_upload_secure(file: UploadFile) -> tuple[str, str, str, int, str]:
    """Validate and save uploaded file securely.
    Returns (original_filename, relative_stored_path, sha256_hash, file_size, mime_type).
    """
    orig = sanitize_filename(file.filename or "upload.pdf")
    ext = Path(orig).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    data = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(data) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    # Light magic byte verification for PDF / PNG / JPEG
    if ext == ".pdf" and not data[:5].startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="Invalid PDF file signature.")
    if ext == ".png" and not data[:8].startswith(b"\x89PNG\r\n\x1a\n"):
        raise HTTPException(status_code=400, detail="Invalid PNG file signature.")
    if ext in {".jpg", ".jpeg"} and not data[:3].startswith(b"\xff\xd8\xff"):
        raise HTTPException(status_code=400, detail="Invalid JPEG file signature.")

    digest = sha256_bytes(data)
    unique_name = f"{uuid.uuid4().hex}_{orig}"
    target_path = settings.uploads_dir / unique_name
    target_path.write_bytes(data)

    mime = file.content_type or "application/pdf"
    if ext == ".pdf":
        mime = "application/pdf"
    elif ext == ".csv":
        mime = "text/csv"
    elif ext in {".xlsx", ".xls"}:
        mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    elif ext == ".png":
        mime = "image/png"
    elif ext in {".jpg", ".jpeg"}:
        mime = "image/jpeg"

    return orig, str(target_path), digest, len(data), mime
