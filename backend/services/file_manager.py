"""Safe file validation, path sanitization, and local storage management."""

from __future__ import annotations

import uuid
from io import BytesIO
from pathlib import Path
from typing import Set, Tuple

import cv2
from fastapi import HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

from backend.config import Settings

ALLOWED_IMAGE_EXTENSIONS: Set[str] = {".jpg", ".jpeg", ".png"}
ALLOWED_IMAGE_FORMATS: Set[str] = {"JPEG", "PNG"}
ALLOWED_VIDEO_EXTENSIONS: Set[str] = {".mp4", ".mov", ".avi", ".webm", ".mkv"}


class FileManager:
    """Handles validated media uploads and safe relative storage paths."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.settings.ensure_directories()

    def to_relative_path(self, path: Path) -> str:
        """Convert an absolute path inside storage_dir into a POSIX relative path."""
        resolved = path.resolve()
        storage_root = self.settings.storage_dir.resolve()
        try:
            rel = resolved.relative_to(storage_root)
        except ValueError as exc:
            raise ValueError(f"Path escapes storage directory: {path}") from exc
        return rel.as_posix()

    def resolve_storage_path(self, rel_path: str) -> Path:
        """Resolve a relative storage path while preventing path traversal."""
        cleaned = rel_path.replace("\\", "/").lstrip("/")
        if cleaned.startswith("storage/"):
            cleaned = cleaned[len("storage/") :]
        candidate = (self.settings.storage_dir / cleaned).resolve()
        storage_root = self.settings.storage_dir.resolve()
        if storage_root != candidate and storage_root not in candidate.parents:
            raise HTTPException(status_code=400, detail="Invalid storage file reference.")
        return candidate

    def to_public_url(self, rel_path: str | None) -> str | None:
        """Return the /storage/... URL for a storage-relative path."""
        if not rel_path:
            return None
        cleaned = rel_path.replace("\\", "/").lstrip("/")
        if cleaned.startswith("storage/"):
            return f"/{cleaned}"
        return f"/storage/{cleaned}"

    async def save_validated_image(self, upload: UploadFile) -> Tuple[Path, str, int, int]:
        """Validate uploaded image type, size, and integrity; persist original copy."""
        original_name = Path(upload.filename or "upload.jpg").name
        ext = Path(original_name).suffix.lower()
        if ext not in ALLOWED_IMAGE_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail="Unsupported image format. Please upload a JPG, JPEG, or PNG underwater photograph.",
            )

        content = await upload.read()
        max_bytes = self.settings.max_upload_image_mb * 1024 * 1024
        if not content:
            raise HTTPException(status_code=400, detail="Uploaded image file is empty.")
        if len(content) > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"Image exceeds maximum allowed size of {self.settings.max_upload_image_mb} MB.",
            )

        try:
            with Image.open(BytesIO(content), formats=["JPEG", "PNG"]) as img:
                fmt = (img.format or "").upper()
                if fmt not in ALLOWED_IMAGE_FORMATS:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Invalid image content format ({fmt or 'unknown'}). Expected JPEG or PNG.",
                    )
                img.verify()

            with Image.open(BytesIO(content), formats=["JPEG", "PNG"]) as img_dim:
                width, height = img_dim.size
        except HTTPException:
            raise
        except (UnidentifiedImageError, OSError, ValueError, ModuleNotFoundError, ImportError) as exc:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is not a valid readable JPEG or PNG image.",
            ) from exc

        safe_ext = ".png" if fmt == "PNG" else ".jpg"
        file_id = uuid.uuid4().hex
        dest_path = self.settings.image_uploads_dir / f"{file_id}{safe_ext}"
        dest_path.write_bytes(content)
        return dest_path, self.to_relative_path(dest_path), width, height

    async def save_validated_video(
        self, upload: UploadFile, max_duration_override: int | None = None
    ) -> Tuple[Path, str, dict]:
        """Validate uploaded video file size, container readability, and duration limits."""
        original_name = Path(upload.filename or "expedition.mp4").name
        ext = Path(original_name).suffix.lower()
        if ext not in ALLOWED_VIDEO_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail="Unsupported video format. Please upload an MP4 video (or locally supported MOV/AVI/WEBM).",
            )

        max_bytes = self.settings.max_upload_video_mb * 1024 * 1024
        file_id = uuid.uuid4().hex
        dest_path = self.settings.video_uploads_dir / f"{file_id}{ext}"

        total_bytes = 0
        try:
            with dest_path.open("wb") as out_f:
                while True:
                    chunk = await upload.read(1024 * 1024)
                    if not chunk:
                        break
                    total_bytes += len(chunk)
                    if total_bytes > max_bytes:
                        raise HTTPException(
                            status_code=413,
                            detail=f"Video exceeds maximum allowed upload size of {self.settings.max_upload_video_mb} MB.",
                        )
                    out_f.write(chunk)

            if total_bytes == 0:
                raise HTTPException(status_code=400, detail="Uploaded video file is empty.")

            cap = cv2.VideoCapture(str(dest_path))
            if not cap.isOpened():
                cap.release()
                raise HTTPException(
                    status_code=400,
                    detail="Local OpenCV codec could not open this video file. Please convert to standard H.264 MP4.",
                )

            fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
            ok, _ = cap.read()
            cap.release()

            if not ok or width <= 0 or height <= 0:
                raise HTTPException(
                    status_code=400,
                    detail="Video stream appears corrupt or has no decodable frames.",
                )

            if fps <= 0.0:
                fps = 24.0
            duration_sec = round(frame_count / fps, 2) if frame_count > 0 else 0.0

            allowed_duration = (
                min(max_duration_override, self.settings.hard_max_video_duration_seconds)
                if max_duration_override is not None and max_duration_override > 0
                else self.settings.max_video_duration_seconds
            )
            if duration_sec > allowed_duration:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Video duration ({duration_sec:.1f}s) exceeds the configured local CPU limit "
                        f"({allowed_duration}s). Trim the clip or increase the configurable duration limit up to "
                        f"{self.settings.hard_max_video_duration_seconds}s."
                    ),
                )

            metadata = {
                "fps": round(fps, 3),
                "frame_count": frame_count,
                "duration_sec": duration_sec,
                "width": width,
                "height": height,
                "size_bytes": total_bytes,
            }
            return dest_path, self.to_relative_path(dest_path), metadata
        except Exception:
            if dest_path.exists():
                dest_path.unlink(missing_ok=True)
            raise
