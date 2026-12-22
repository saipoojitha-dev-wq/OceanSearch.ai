"""Pydantic schemas for the Digital Marine Field Journal."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from .common import SourceReference


class JournalCreateRequest(BaseModel):
    """Request payload for POST /api/journal."""

    title: str = Field(..., min_length=1, max_length=200)
    analysis_id: Optional[str] = None
    entry_type: str = Field(default="photo", pattern="^(photo|video|field_note)$")
    personal_notes: str = Field(default="", max_length=10000)
    observation_location: Optional[str] = Field(default=None, max_length=250)
    observation_depth_m: Optional[float] = Field(default=None, ge=0.0, le=11500.0)
    water_temp_c: Optional[float] = Field(default=None, ge=-5.0, le=45.0)
    bookmarked: bool = False
    # Optional direct fields when saving a manual field note or enriched payload
    ai_summary: Optional[str] = None
    organisms: Optional[List[Dict[str, Any]]] = None
    counts_summary: Optional[Dict[str, Any]] = None
    video_timestamps: Optional[List[Dict[str, Any]]] = None
    snapshots: Optional[List[str]] = None
    scientific_references: Optional[List[SourceReference]] = None


class JournalUpdateRequest(BaseModel):
    """Request payload for PUT /api/journal/{entry_id}."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    personal_notes: Optional[str] = Field(default=None, max_length=10000)
    observation_location: Optional[str] = Field(default=None, max_length=250)
    observation_depth_m: Optional[float] = Field(default=None, ge=0.0, le=11500.0)
    water_temp_c: Optional[float] = Field(default=None, ge=-5.0, le=45.0)
    bookmarked: Optional[bool] = None
    ai_summary: Optional[str] = None


class JournalEntryResponse(BaseModel):
    """Persistent field journal entry representation."""

    id: str
    title: str
    analysis_id: Optional[str] = None
    entry_type: str
    original_media_path: Optional[str] = None
    annotated_media_path: Optional[str] = None
    original_media_url: Optional[str] = None
    annotated_media_url: Optional[str] = None
    snapshots: List[str] = Field(default_factory=list)
    organisms: List[Dict[str, Any]] = Field(default_factory=list)
    counts_summary: Dict[str, Any] = Field(default_factory=dict)
    video_timestamps: List[Dict[str, Any]] = Field(default_factory=list)
    ai_summary: Optional[str] = None
    personal_notes: str = ""
    scientific_references: List[Dict[str, Any]] = Field(default_factory=list)
    observation_location: Optional[str] = None
    observation_depth_m: Optional[float] = None
    water_temp_c: Optional[float] = None
    bookmarked: bool = False
    model_used: Optional[str] = None
    created_at: str
    updated_at: str


class JournalListResponse(BaseModel):
    """Response payload for GET /api/journal."""

    total: int
    entries: List[JournalEntryResponse] = Field(default_factory=list)
