"""OBIS (Ocean Biodiversity Information System) v3 API integration."""

from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Dict, List, Optional, Tuple

from backend.schemas.common import SourceReference
from backend.schemas.species import (
    DistributionBounds,
    DistributionResponse,
    OccurrenceRecord,
)
from backend.services.http_cache import CachedHttpClient


class ObisService:
    """Fetches real marine occurrence records and taxon metadata from OBIS v3."""

    BASE_URL = "https://api.obis.org/v3"

    def __init__(self, http: CachedHttpClient) -> None:
        self.http = http

    def get_taxon(self, aphia_id: int) -> Tuple[Optional[Dict[str, Any]], bool, str]:
        data, cached, ts = self.http.get_json(
            cache_key=f"obis:taxon:{aphia_id}",
            source="OBIS v3",
            url=f"{self.BASE_URL}/taxon/{aphia_id}",
        )
        if isinstance(data, dict) and data.get("results"):
            return data["results"][0], cached, ts
        return None, cached, ts

    def get_occurrences(
        self,
        *,
        aphia_id: int,
        scientific_name: str,
        common_name: Optional[str] = None,
        limit: int = 250,
        offset: int = 0,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        min_depth: Optional[float] = None,
        max_depth: Optional[float] = None,
        min_lat: Optional[float] = None,
        max_lat: Optional[float] = None,
        min_lon: Optional[float] = None,
        max_lon: Optional[float] = None,
    ) -> DistributionResponse:
        safe_limit = max(1, min(int(limit), 500))
        safe_offset = max(0, int(offset))

        params: Dict[str, Any] = {
            "taxonid": aphia_id,
            "size": safe_limit,
            "offset": safe_offset,
        }
        if start_date:
            params["startdate"] = start_date
        if end_date:
            params["enddate"] = end_date
        if min_depth is not None:
            params["startdepth"] = min_depth
        if max_depth is not None:
            params["enddepth"] = max_depth

        if all(v is not None for v in (min_lat, max_lat, min_lon, max_lon)):
            # Construct closed WKT polygon from bounding box
            params["geometry"] = (
                f"POLYGON(({min_lon} {min_lat}, {max_lon} {min_lat}, "
                f"{max_lon} {max_lat}, {min_lon} {max_lat}, {min_lon} {min_lat}))"
            )

        param_hash = hashlib.sha256(json.dumps(params, sort_keys=True).encode()).hexdigest()[:16]
        data, cached, retrieved_at = self.http.get_json(
            cache_key=f"obis:occ:{aphia_id}:{param_hash}",
            source="OBIS v3",
            url=f"{self.BASE_URL}/occurrence",
            params=params,
        )

        raw_results: List[Dict[str, Any]] = []
        total_available = 0
        if isinstance(data, dict):
            total_available = int(data.get("total") or 0)
            raw_results = data.get("results") or []

        valid_records: List[OccurrenceRecord] = []
        excluded = 0

        for idx, rec in enumerate(raw_results):
            if not isinstance(rec, dict):
                excluded += 1
                continue
            lat_raw = rec.get("decimalLatitude")
            lon_raw = rec.get("decimalLongitude")
            try:
                lat = float(lat_raw)
                lon = float(lon_raw)
            except (TypeError, ValueError):
                excluded += 1
                continue

            if (
                math.isnan(lat)
                or math.isnan(lon)
                or lat < -90.0
                or lat > 90.0
                or lon < -180.0
                or lon > 180.0
                or (lat == 0.0 and lon == 0.0)
            ):
                excluded += 1
                continue

            occ_id = str(rec.get("id") or f"{aphia_id}_{safe_offset}_{idx}")
            depth_val = rec.get("depth")
            if depth_val is None:
                depth_val = rec.get("minimumDepthInMeters")

            valid_records.append(
                OccurrenceRecord(
                    occurrence_id=occ_id,
                    scientific_name=str(rec.get("scientificName") or scientific_name),
                    aphia_id=int(rec["aphiaID"]) if rec.get("aphiaID") else aphia_id,
                    latitude=round(lat, 5),
                    longitude=round(lon, 5),
                    event_date=rec.get("eventDate") or rec.get("date_year"),
                    depth_m=float(depth_val) if depth_val is not None else None,
                    minimum_depth_m=(
                        float(rec["minimumDepthInMeters"])
                        if rec.get("minimumDepthInMeters") is not None
                        else None
                    ),
                    maximum_depth_m=(
                        float(rec["maximumDepthInMeters"])
                        if rec.get("maximumDepthInMeters") is not None
                        else None
                    ),
                    dataset_name=rec.get("datasetName") or rec.get("bibliographicCitation"),
                    dataset_id=rec.get("dataset_id"),
                    institution_code=rec.get("institutionCode"),
                    basis_of_record=rec.get("basisOfRecord"),
                    water_body=rec.get("waterBody"),
                    country=rec.get("country"),
                    source_url=f"https://obis.org/occurrence/{occ_id}",
                )
            )

        bounds = None
        if valid_records:
            lats = [r.latitude for r in valid_records]
            lons = [r.longitude for r in valid_records]
            bounds = DistributionBounds(
                min_lat=min(lats),
                max_lat=max(lats),
                min_lon=min(lons),
                max_lon=max(lons),
            )

        warning = None
        if total_available == 0 or not valid_records:
            warning = (
                "No geolocated OBIS occurrence records were returned for this taxon and filter set."
            )

        return DistributionResponse(
            taxon_id=aphia_id,
            scientific_name=scientific_name,
            common_name=common_name,
            total_available=total_available,
            retrieved_count=len(raw_results),
            plotted_count=len(valid_records),
            excluded_invalid_count=excluded,
            bounds=bounds,
            records=valid_records,
            filters_applied={k: v for k, v in params.items() if k != "taxonid"},
            references=[
                SourceReference(
                    name="OBIS — Ocean Biodiversity Information System",
                    url=f"https://obis.org/taxon/{aphia_id}",
                    retrieved_at=retrieved_at,
                    note="Historical marine occurrence records via OBIS v3 REST API.",
                ),
                SourceReference(
                    name="WoRMS — World Register of Marine Species",
                    url=f"https://www.marinespecies.org/aphia.php?p=taxdetails&id={aphia_id}",
                    retrieved_at=retrieved_at,
                ),
            ],
            cached=cached,
            retrieved_at=retrieved_at,
            warning=warning,
        )
