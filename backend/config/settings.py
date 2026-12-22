"""Centralised configuration for OceanSearch.ai backend."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import List

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_origins(value: str | None) -> List[str]:
    if not value:
        return [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
    return [item.strip() for item in value.split(",") if item.strip()]


class Settings:
    """Application settings resolved from environment variables with safe local defaults."""

    def __init__(self) -> None:
        self.project_root: Path = PROJECT_ROOT
        self.models_dir: Path = PROJECT_ROOT / "models"

        storage_env = os.getenv("STORAGE_DIR", "storage")
        storage_path = Path(storage_env)
        self.storage_dir: Path = (
            storage_path if storage_path.is_absolute() else PROJECT_ROOT / storage_path
        )

        self.uploads_dir: Path = self.storage_dir / "uploads"
        self.image_uploads_dir: Path = self.uploads_dir / "images"
        self.video_uploads_dir: Path = self.uploads_dir / "videos"
        self.annotated_dir: Path = self.storage_dir / "annotated"
        self.snapshots_dir: Path = self.storage_dir / "snapshots"
        self.reports_dir: Path = self.storage_dir / "reports"
        self.cache_dir: Path = self.storage_dir / "cache"
        self.tmp_dir: Path = self.storage_dir / "tmp"
        self.ultralytics_dir: Path = self.storage_dir / ".ultralytics"

        db_env = os.getenv("DATABASE_PATH", "storage/oceansearch.db")
        db_path = Path(db_env)
        self.database_path: Path = (
            db_path if db_path.is_absolute() else PROJECT_ROOT / db_path
        )

        # Ensure Ultralytics stores configuration inside workspace storage
        os.environ.setdefault("YOLO_CONFIG_DIR", str(self.ultralytics_dir))

        # Server
        self.backend_host: str = os.getenv("BACKEND_HOST", "127.0.0.1")
        self.backend_port: int = int(os.getenv("BACKEND_PORT", "8000"))
        self.cors_origins: List[str] = _parse_origins(os.getenv("CORS_ORIGINS"))

        # Models
        self.mbari_model_path: Path = self.models_dir / "mbari_315k_yolov8.pt"
        self.custom_model_path: Path = self.models_dir / "marine_detection_v1.pt"
        self.yolo_world_model_path: Path = self.models_dir / "yolov8s-worldv2.pt"
        self.yolo_device: str = os.getenv("YOLO_DEVICE", "cpu")
        self.inference_imgsz: int = int(os.getenv("INFERENCE_IMGSZ", "640"))
        self.default_confidence_threshold: float = float(
            os.getenv("DEFAULT_CONFIDENCE_THRESHOLD", "0.25")
        )
        self.uncertain_confidence_threshold: float = float(
            os.getenv("UNCERTAIN_CONFIDENCE_THRESHOLD", "0.45")
        )

        # Upload & Video Limits (CPU-friendly defaults)
        self.max_upload_image_mb: int = int(os.getenv("MAX_UPLOAD_IMAGE_MB", "20"))
        self.max_upload_video_mb: int = int(os.getenv("MAX_UPLOAD_VIDEO_MB", "100"))
        self.max_video_duration_seconds: int = int(
            os.getenv("MAX_VIDEO_DURATION_SECONDS", "120")
        )
        self.hard_max_video_duration_seconds: int = int(
            os.getenv("HARD_MAX_VIDEO_DURATION_SECONDS", "600")
        )
        self.default_video_sample_interval_sec: float = float(
            os.getenv("DEFAULT_VIDEO_SAMPLE_INTERVAL_SEC", "1.0")
        )
        self.max_video_sampled_frames: int = int(
            os.getenv("MAX_VIDEO_SAMPLED_FRAMES", "120")
        )

        # External Scientific APIs & Generative AI
        self.gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()
        self.gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
        self.iucn_api_token: str = os.getenv("IUCN_API_TOKEN", "").strip()
        self.enable_fishbase_parquet: bool = _parse_bool(
            os.getenv("ENABLE_FISHBASE_PARQUET"), True
        )
        self.fishbase_parquet_base_url: str = os.getenv(
            "FISHBASE_PARQUET_BASE_URL",
            "https://huggingface.co/datasets/cboettig/fishbase/resolve/main/data/fb",
        ).strip()
        self.api_cache_ttl_seconds: int = int(
            os.getenv("API_CACHE_TTL_SECONDS", "86400")
        )
        self.http_timeout_seconds: float = float(
            os.getenv("HTTP_TIMEOUT_SECONDS", "15.0")
        )
        self.http_user_agent: str = (
            "OceanSearchAI/1.0 (Scientific Marine Exploration Platform; "
            "contact@oceansearch.local)"
        )

    def ensure_directories(self) -> None:
        """Create required local storage directories if absent."""
        for directory in [
            self.storage_dir,
            self.uploads_dir,
            self.image_uploads_dir,
            self.video_uploads_dir,
            self.annotated_dir,
            self.snapshots_dir,
            self.reports_dir,
            self.cache_dir,
            self.tmp_dir,
            self.ultralytics_dir,
            self.database_path.parent,
        ]:
            directory.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached singleton Settings instance."""
    settings = Settings()
    settings.ensure_directories()
    return settings
