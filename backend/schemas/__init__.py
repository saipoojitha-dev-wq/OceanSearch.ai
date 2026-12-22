"""Pydantic schema package for OceanSearch.ai."""

from .analysis import (
    DetectedOrganism,
    ImageAnalysisResponse,
    TimelineObservation,
    VideoAnalysisResponse,
    VideoJobStatusResponse,
)
from .chat import ChatMessageRequest, ChatMessageResponse, CitationItem
from .common import HealthResponse, ModelInfo, ModelsListResponse, SourceReference
from .journal import (
    JournalCreateRequest,
    JournalEntryResponse,
    JournalListResponse,
    JournalUpdateRequest,
)
from .species import (
    DistributionResponse,
    OccurrenceRecord,
    SpeciesDetailResponse,
    SpeciesSearchResponse,
    SpeciesSummaryItem,
)

__all__ = [
    "BoundingBox",
    "ChatMessageRequest",
    "ChatMessageResponse",
    "CitationItem",
    "DetectedOrganism",
    "DistributionResponse",
    "HealthResponse",
    "ImageAnalysisResponse",
    "JournalCreateRequest",
    "JournalEntryResponse",
    "JournalListResponse",
    "JournalUpdateRequest",
    "ModelInfo",
    "ModelsListResponse",
    "OccurrenceRecord",
    "SourceReference",
    "SpeciesDetailResponse",
    "SpeciesSearchResponse",
    "SpeciesSummaryItem",
    "TimelineObservation",
    "VideoAnalysisResponse",
    "VideoJobStatusResponse",
]
