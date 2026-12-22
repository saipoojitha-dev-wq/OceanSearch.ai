"""Marine Encyclopedia API routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from backend.schemas.species import SpeciesDetailResponse, SpeciesSearchResponse
from backend.services.container import get_container

router = APIRouter(prefix="/api/species", tags=["species"])


@router.get("/search", response_model=SpeciesSearchResponse)
def search_species(
    q: str = Query(..., min_length=1, max_length=120, description="Common or scientific marine species name"),
) -> SpeciesSearchResponse:
    """Search WoRMS by common or scientific marine name."""
    c = get_container()
    return c.species_service.search(q)


@router.get("/{taxon_id}", response_model=SpeciesDetailResponse)
def get_species_detail(taxon_id: int) -> SpeciesDetailResponse:
    """Return full taxonomic classification, references, conservation record, and licensed photo."""
    c = get_container()
    detail = c.species_service.get_detail(taxon_id)
    if detail is None:
        raise HTTPException(
            status_code=404,
            detail=f"No marine taxonomic record found for WoRMS AphiaID {taxon_id}.",
        )
    return detail
