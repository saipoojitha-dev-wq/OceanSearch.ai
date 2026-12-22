"""Pydantic schemas for Marine Encyclopedia and Ocean Atlas."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from .common import SourceReference


class SpeciesSummaryItem(BaseModel):
    """Search hit returned by GET /api/species/search."""

    taxon_id: int
    scientific_name: str
    authority: Optional[str] = None
    common_name: Optional[str] = None
    rank: Optional[str] = None
    status: Optional[str] = None
    is_marine: Optional[bool] = None
    classification_summary: Optional[str] = None
    source: str = "WoRMS"
    source_url: Optional[str] = None


class SpeciesSearchResponse(BaseModel):
    """Response for GET /api/species/search."""

    query: str
    total: int
    results: List[SpeciesSummaryItem] = Field(default_factory=list)
    cached: bool = False
    retrieved_at: str
    warning: Optional[str] = None


class SpeciesImageInfo(BaseModel):
    """Licensed species photograph metadata with explicit attribution."""

    url: str
    title: Optional[str] = None
    license: Optional[str] = None
    attribution: Optional[str] = None
    source_url: Optional[str] = None


class ConservationInfo(BaseModel):
    """IUCN Red List or conservation record with explicit uncertainty handling."""

    status_code: Optional[str] = None
    status_label: str = "Information unavailable"
    assessment_date: Optional[str] = None
    population_trend: Optional[str] = None
    threats: List[str] = Field(default_factory=list)
    source_name: str = "IUCN Red List"
    source_url: Optional[str] = None
    available: bool = False
    note: str = (
        "Lack of a conservation record does not indicate that a species is safe or endangered."
    )


class SpeciesDetailResponse(BaseModel):
    """Detailed species dossier returned by GET /api/species/{taxon_id}."""

    taxon_id: int
    accepted_scientific_name: str
    authority: Optional[str] = None
    taxonomic_status: Optional[str] = None
    rank: Optional[str] = None
    common_names: List[str] = Field(default_factory=list)
    primary_common_name: Optional[str] = None
    classification: Dict[str, Optional[str]] = Field(default_factory=dict)
    is_marine: Optional[bool] = None
    is_brackish: Optional[bool] = None
    is_freshwater: Optional[bool] = None
    habitat: str = "Information unavailable"
    diet: str = "Information unavailable"
    behaviour: str = "Information unavailable"
    interesting_facts: List[str] = Field(default_factory=list)
    depth_range_m: Optional[str] = None
    geographical_distribution: str = "Information unavailable"
    environmental_threats: str = "Information unavailable"
    conservation: ConservationInfo
    image: Optional[SpeciesImageInfo] = None
    obis_occurrence_count: Optional[int] = None
    references: List[SourceReference] = Field(default_factory=list)
    cached: bool = False
    retrieved_at: str
    warnings: List[str] = Field(default_factory=list)


class OccurrenceRecord(BaseModel):
    """Validated geolocated OBIS occurrence record."""

    occurrence_id: str
    scientific_name: str
    aphia_id: Optional[int] = None
    latitude: float
    longitude: float
    event_date: Optional[str] = None
    depth_m: Optional[float] = None
    minimum_depth_m: Optional[float] = None
    maximum_depth_m: Optional[float] = None
    dataset_name: Optional[str] = None
    dataset_id: Optional[str] = None
    institution_code: Optional[str] = None
    basis_of_record: Optional[str] = None
    water_body: Optional[str] = None
    country: Optional[str] = None
    source_url: Optional[str] = None


class DistributionBounds(BaseModel):
    """Geographic bounding box covering plotted OBIS occurrence records."""

    min_lat: float
    max_lat: float
    min_lon: float
    max_lon: float


class DistributionResponse(BaseModel):
    """Response payload for GET /api/distribution/{taxon_id}."""

    taxon_id: int
    scientific_name: str
    common_name: Optional[str] = None
    total_available: int
    retrieved_count: int
    plotted_count: int
    excluded_invalid_count: int
    bounds: Optional[DistributionBounds] = None
    records: List[OccurrenceRecord] = Field(default_factory=list)
    filters_applied: Dict[str, Any] = Field(default_factory=dict)
    scientific_disclaimer: str = (
        "These points represent historical species occurrence records archived in OBIS. "
        "They do not show live animal tracking, do not represent the complete global range "
        "or population size, and do not indicate where a user's uploaded media was recorded."
    )
    references: List[SourceReference] = Field(default_factory=list)
    cached: bool = False
    retrieved_at: str
    warning: Optional[str] = None
