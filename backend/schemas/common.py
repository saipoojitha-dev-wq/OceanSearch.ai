"""Shared Pydantic schemas for OceanSearch.ai."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class SourceReference(BaseModel):
    """Attribution and provenance link for external scientific databases or models."""

    name: str
    url: Optional[str] = None
    retrieved_at: Optional[str] = None
    note: Optional[str] = None


class BoundingBox(BaseModel):
    """Pixel-space bounding box coordinates [x1, y1, x2, y2]."""

    x1: float
    y1: float
    x2: float
    y2: float


class ModelInfo(BaseModel):
    """Metadata describing an available marine detection model."""

    id: str
    name: str
    role: str
    architecture: str
    file_name: str
    exists: bool
    downloadable: bool = False
    is_default: bool
    loaded: bool = False
    device: str
    num_classes: Optional[int] = None
    sample_labels: List[str] = Field(default_factory=list)
    source: str
    source_url: Optional[str] = None
    limitations: str


class ModelsListResponse(BaseModel):
    """Response for GET /api/models."""

    models: List[ModelInfo]
    active_model_id: Optional[str] = None
    device: str


class HealthResponse(BaseModel):
    """Response for GET /api/health."""

    status: str
    app_name: str = "OceanSearch.ai"
    version: str = "1.0.0"
    device: str
    cuda_available: bool
    models: Dict[str, Any]
    capabilities: Dict[str, Any]
