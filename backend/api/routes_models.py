"""Model inspection and dynamic label listing endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from backend.schemas.common import ModelsListResponse
from backend.services.container import get_container

router = APIRouter(prefix="/api", tags=["models"])


@router.get("/models", response_model=ModelsListResponse)
def list_models() -> ModelsListResponse:
    """List supported AI detection models and their current status."""
    c = get_container()
    return ModelsListResponse(
        models=c.model_manager.list_models(),
        active_model_id=c.model_manager.active_model_id,
        device=c.model_manager.resolve_device(),
    )


@router.get("/models/{model_id}/labels")
def get_model_labels(
    model_id: str,
    query: str = Query(default="", description="Optional substring filter for model labels"),
    limit: int = Query(default=100, ge=1, le=500),
) -> dict:
    """Dynamically inspect supported class labels from the requested YOLO model."""
    c = get_container()
    try:
        labels = c.model_manager.get_all_labels(model_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    q = query.strip().lower()
    filtered = [lbl for lbl in labels if q in lbl.lower()] if q else labels
    return {
        "model_id": model_id,
        "total_classes": len(labels),
        "matched_classes": len(filtered),
        "labels": filtered[:limit],
    }
