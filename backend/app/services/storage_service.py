import uuid
from pathlib import Path
from fastapi import UploadFile

from app.core.config import get_settings
from app.services.cv_pipeline import validate_and_sanitize_image


async def save_validated_image(upload: UploadFile, subfolder: str) -> tuple[str, bytes, str]:
    settings = get_settings()
    raw = await upload.read()
    sanitized, sha, _w, _h = validate_and_sanitize_image(raw, settings.MAX_UPLOAD_BYTES)

    target_dir: Path = settings.UPLOAD_DIR / subfolder
    target_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.jpg"
    file_path = target_dir / filename
    file_path.write_bytes(sanitized)

    relative_url = f"/uploads/{subfolder}/{filename}"
    return relative_url, sanitized, sha
