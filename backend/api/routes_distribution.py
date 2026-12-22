"""Ocean Atlas geographical occurrence distribution routes."""

from __future__ import annotations

from typing import Optional

import httpx
from fastapi import APIRouter, HTTPException, Query

from backend.database.repository import utc_now_iso
from backend.schemas.species import DistributionResponse
from backend.services.container import get_container

router = APIRouter(prefix="/api/distribution", tags=["distribution"])


@router.get("/{taxon_id}", response_model=DistributionResponse)
def get_taxon_distribution(
    taxon_id: int,
    limit: int = Query(default=250, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    start_date: Optional[str] = Query(default=None, description="YYYY-MM-DD"),
    end_date: Optional[str] = Query(default=None, description="YYYY-MM-DD"),
    min_depth: Optional[float] = Query(default=None, ge=0),
    max_depth: Optional[float] = Query(default=None, ge=0),
    min_lat: Optional[float] = Query(default=None, ge=-90, le=90),
    max_lat: Optional[float] = Query(default=None, ge=-90, le=90),
    min_lon: Optional[float] = Query(default=None, ge=-180, le=180),
    max_lon: Optional[float] = Query(default=None, ge=-180, le=180),
) -> DistributionResponse:
    """Fetch validated historical marine occurrence records from OBIS for an accepted AphiaID."""
    c = get_container()

    # Resolve scientific name from WoRMS/OBIS first
    scientific_name = f"Taxon {taxon_id}"
    common_name: Optional[str] = None
    try:
        worms_rec, _, _ = c.worms_service.get_record(taxon_id)
        if worms_rec:
            scientific_name = worms_rec.get("valid_name") or worms_rec.get("scientificname") or scientific_name
        verns = c.worms_service.get_vernaculars(taxon_id)
        if verns:
            common_name = verns[0]
    except httpx.HTTPError:
        pass

    try:
        return c.obis_service.get_occurrences(
            aphia_id=taxon_id,
            scientific_name=scientific_name,
            common_name=common_name,
            limit=limit,
            offset=offset,
            start_date=start_date,
            end_date=end_date,
            min_depth=min_depth,
            max_depth=max_depth,
            min_lat=min_lat,
            max_lat=max_lat,
            min_lon=min_lon,
            max_lon=max_lon,
        )
    except httpx.HTTPError as exc:
        return DistributionResponse(
            taxon_id=taxon_id,
            scientific_name=scientific_name,
            common_name=common_name,
            total_available=0,
            retrieved_count=0,
            plotted_count=0,
            excluded_invalid_count=0,
            retrieved_at=utc_now_iso(),
            warning=f"OBIS occurrence query failed ({exc}). Please retry shortly.",
        )
