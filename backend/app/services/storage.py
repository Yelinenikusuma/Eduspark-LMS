import secrets
from pathlib import Path
from fastapi import HTTPException, UploadFile, status
from app.config import settings
from app.utils.validators import safe_filename, validate_filename_ext


def validate_upload_content(content: bytes, filename_ext: str) -> None:
    signatures = {
        ".pdf": (b"%PDF-",),
        ".png": (b"\x89PNG\r\n\x1a\n",),
        ".jpg": (b"\xff\xd8\xff",),
        ".jpeg": (b"\xff\xd8\xff",),
        ".webp": (b"RIFF",),
        ".zip": (b"PK\x03\x04", b"PK\x05\x06"),
        ".docx": (b"PK\x03\x04",),
        ".pptx": (b"PK\x03\x04",),
        ".mp4": (b"\x00\x00\x00",),
    }
    if filename_ext in signatures:
        if not any(content.startswith(signature) for signature in signatures[filename_ext]):
            raise HTTPException(
                status_code=400,
                detail=f"The uploaded file content does not match the {filename_ext} extension.",
            )


async def save_upload_file(
    upload: UploadFile,
    *,
    subfolder: str,
    allowed_exts: set[str],
    max_size_mb: int | None = None,
) -> dict:
    """Validate and save uploaded file using configured storage backend.

    Supports local disk by default. Cloudinary/S3 credentials can be wired
    via environment variables when STORAGE_BACKEND is set accordingly.
    """
    if not upload or not upload.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="No file provided."
        )

    try:
        ext = validate_filename_ext(upload.filename, allowed_exts)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )

    content = await upload.read()
    validate_upload_content(content, ext)
    limit_bytes = (max_size_mb or settings.MAX_UPLOAD_SIZE_MB) * 1024 * 1024
    if len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty."
        )
    if len(content) > limit_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {max_size_mb or settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    original = safe_filename(upload.filename)
    unique_name = f"{secrets.token_hex(8)}_{original}"
    target_dir: Path = settings.UPLOAD_DIR / subfolder
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / unique_name

    # Prevent path traversal
    if settings.UPLOAD_DIR.resolve() not in target_path.resolve().parents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid upload path."
        )

    target_path.write_bytes(content)

    return {
        "file_url": f"/api/uploads/{subfolder}/{unique_name}",
        "file_name": original,
        "stored_name": unique_name,
        "file_type": ext.lstrip(".").upper(),
        "file_size_bytes": len(content),
    }
