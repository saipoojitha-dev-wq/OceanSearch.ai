"""Health and runtime diagnostics endpoints."""

from __future__ import annotations

import torch
from fastapi import APIRouter

from backend.schemas.common import HealthResponse
from backend.services.container import get_container

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Return service status, device diagnostics, model file availability, and optional API flags."""
    c = get_container()
    models_info = {
        m.id: {
            "exists": m.exists,
            "downloadable": m.downloadable,
            "loaded": m.loaded,
            "file": m.file_name,
        }
        for m in c.model_manager.list_models()
    }
    all_available = all(
        item["exists"] or item["downloadable"] for item in models_info.values()
    )
    return HealthResponse(
        status="ok" if all_available else "degraded",
        device=c.model_manager.resolve_device(),
        cuda_available=bool(torch.cuda.is_available()),
        models=models_info,
        capabilities={
            "gemini_configured": bool(c.settings.gemini_api_key),
            "gemini_model": c.settings.gemini_model,
            "iucn_configured": bool(c.settings.iucn_api_token),
            "fishbase_parquet_enabled": c.settings.enable_fishbase_parquet,
            "max_upload_image_mb": c.settings.max_upload_image_mb,
            "max_upload_video_mb": c.settings.max_upload_video_mb,
            "max_video_duration_seconds": c.settings.max_video_duration_seconds,
            "hard_max_video_duration_seconds": c.settings.hard_max_video_duration_seconds,
        },
    )
