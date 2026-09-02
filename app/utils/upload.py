"""图片校验与保存校验。"""
import os
import time
import uuid

from fastapi import UploadFile

from app.core.config import settings


def validate_image(file: UploadFile) -> str:
    """校验扩展名与大小，返回规范化的小写扩展名。"""
    filename = file.filename or ""
    ext = (filename.rsplit(".", 1)[-1] if "." in filename else "").lower()
    if ext not in settings.UPLOAD_ALLOWED_EXTS:
        raise ValueError("仅支持 jpg/png/webp 图片")
    content = file.file.read()
    if len(content) > settings.UPLOAD_MAX_SIZE:
        raise ValueError("图片不能超过 2MB")
    file.file.seek(0)
    return ext


def save_image(file: UploadFile) -> str:
    """校验并保存图片，按日期分目录，返回相对 URL。"""
    ext = validate_image(file)
    today = time.strftime("%Y%m%d")
    target_dir = settings.UPLOAD_DIR / today
    target_dir.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.{ext}"
    dest = target_dir / name
    content = file.file.read()
    with open(dest, "wb") as f:
        f.write(content)
    return f"/static/upload/{today}/{name}"
