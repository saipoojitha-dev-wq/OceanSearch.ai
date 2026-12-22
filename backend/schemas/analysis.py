"""Pydantic schemas for Photo Explorer and Video Explorer analyses."""

from __future__ import annotations

from typing import Dict, List, Optional
from pydantic import BaseModel, Field

from .common import BoundingBox


class DetectedOrganism(BaseModel):
    """Single detection with taxonomic identification metadata."""

    detection_id: str
    raw_label: str
    common_name: Optional[str] = None
    scientific_name: Optional[str] = None
    taxonomic_rank: str = "unknown"
    category: str = "Unclassified"
    is_biological: bool = True
    confidence: float
    uncertain: bool = False
    identification_note: str
    taxon_query: Optional[str] = None
    bbox: BoundingBox
    track_id: Optional[int] = None


class GroupedLabelCount(BaseModel):
    """Aggregated count per recognized model label."""

    raw_label: str
    common_name: Optional[str] = None
    scientific_name: Optional[str] = None
    taxonomic_rank: str
    category: str
    is_biological: bool
    count: int
    max_confidence: float
    avg_confidence: float
    uncertain_detections: int
    taxon_query: Optional[str] = None


class ImageAnalysisResponse(BaseModel):
    """Response payload for POST /api/analyze/image."""

    analysis_id: str
    model_id: str
    model_name: str
    device_used: str
    confidence_threshold: float
    uncertain_threshold: float
    imgsz: int
    processing_time_ms: float
    image_width: int
    image_height: int
    original_url: str
    annotated_url: str
    enhanced_url: Optional[str] = None
    enhancement_applied: bool = False
    enhancement_disclaimer: Optional[str] = None
    species_classification_enabled: bool = False
    detection_count: int
    biological_detection_count: int
    uncertain_count: int
    status_message: str
    grouped_counts: List[GroupedLabelCount] = Field(default_factory=list)
    detections: List[DetectedOrganism] = Field(default_factory=list)
    created_at: str


class TimelineObservation(BaseModel):
    """Timestamped observation recorded during underwater video tracking."""

    observation_id: str
    timestamp_sec: float
    timestamp_formatted: str
    frame_index: int
    snapshot_url: Optional[str] = None
    raw_label: str
    common_name: Optional[str] = None
    scientific_name: Optional[str] = None
    taxonomic_rank: str
    category: str
    is_biological: bool
    confidence: float
    uncertain: bool
    track_id: Optional[int] = None
    event_type: str
    description: str
    taxon_query: Optional[str] = None


class TrackedCategorySummary(BaseModel):
    """Summary of per-frame detections vs ByteTrack estimated track counts."""

    raw_label: str
    common_name: Optional[str] = None
    scientific_name: Optional[str] = None
    taxonomic_rank: str
    category: str
    is_biological: bool
    per_frame_detections: int
    estimated_track_count: int
    track_ids: List[int] = Field(default_factory=list)
    max_confidence: float
    first_seen_sec: float
    last_seen_sec: float
    taxon_query: Optional[str] = None


class VideoAnalysisResponse(BaseModel):
    """Completed analysis payload for an underwater video."""

    analysis_id: str
    job_id: str
    model_id: str
    model_name: str
    device_used: str
    confidence_threshold: float
    sample_interval_sec: float
    duration_sec: float
    fps: float
    video_width: int
    video_height: int
    frames_sampled: int
    processing_time_ms: float
    original_video_url: str
    annotated_video_url: Optional[str] = None
    annotated_video_codec: Optional[str] = None
    annotated_video_note: Optional[str] = None
    total_frame_detections: int
    total_estimated_tracks: int
    counting_methodology: str
    observation_summary: str
    categories: List[TrackedCategorySummary] = Field(default_factory=list)
    timeline: List[TimelineObservation] = Field(default_factory=list)
    snapshots: List[str] = Field(default_factory=list)
    created_at: str


class VideoJobStatusResponse(BaseModel):
    """Polling response for GET /api/jobs/{job_id}."""

    job_id: str
    analysis_id: Optional[str] = None
    status: str
    progress: float
    frames_processed: int
    total_frames_to_process: int
    current_stage: str
    error_message: Optional[str] = None
    result: Optional[VideoAnalysisResponse] = None
    created_at: str
    updated_at: str
