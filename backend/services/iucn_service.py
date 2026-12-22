"""Optional IUCN Red List API v4 integration with honest missing-credential handling."""

from __future__ import annotations

from typing import List, Optional

import httpx

from backend.config import Settings
from backend.schemas.species import ConservationInfo
from backend.services.http_cache import CachedHttpClient

IUCN_CATEGORY_LABELS = {
    "EX": "Extinct (EX)",
    "EW": "Extinct in the Wild (EW)",
    "CR": "Critically Endangered (CR)",
    "EN": "Endangered (EN)",
    "VU": "Vulnerable (VU)",
    "NT": "Near Threatened (NT)",
    "LC": "Least Concern (LC)",
    "DD": "Data Deficient (DD)",
    "NE": "Not Evaluated (NE)",
}


class IUCNService:
    """Authorized IUCN Red List API v4 client (optional token)."""

    BASE_URL = "https://api.iucnredlist.org/api/v4"

    def __init__(self, settings: Settings, http: CachedHttpClient) -> None:
        self.settings = settings
        self.http = http

    def get_conservation_status(self, scientific_name: str) -> ConservationInfo:
        """Fetch latest IUCN assessment when IUCN_API_TOKEN is configured; otherwise return honest unavailable status."""
        parts = [p for p in scientific_name.strip().split() if p]
        if len(parts) < 2:
            return ConservationInfo(
                status_label="Information unavailable (species-level binomial required for IUCN assessment)",
                available=False,
            )

        if not self.settings.iucn_api_token:
            return ConservationInfo(
                status_label="Information unavailable (optional IUCN Red List API v4 token not configured)",
                source_url="https://api.iucnredlist.org/api-docs/index.html",
                available=False,
                note=(
                    "Configure IUCN_API_TOKEN in .env to query official IUCN Red List assessments. "
                    "Lack of a conservation record does not indicate that a species is safe or endangered."
                ),
            )

        genus, species = parts[0], parts[1]
        headers = {"Authorization": f"Bearer {self.settings.iucn_api_token}"}
        try:
            data, _, _ = self.http.get_json(
                cache_key=f"iucn:taxon:{genus.lower()}:{species.lower()}",
                source="IUCN Red List API v4",
                url=f"{self.BASE_URL}/taxa/scientific_name",
                params={"genus_name": genus, "species_name": species},
                headers=headers,
            )
            if not isinstance(data, dict):
                return ConservationInfo(
                    status_label="Information unavailable (no matching IUCN Red List record)",
                    available=False,
                )

            assessments = data.get("assessments") or []
            latest = next((a for a in assessments if a.get("latest")), None) or (
                assessments[0] if assessments else None
            )
            if not latest:
                return ConservationInfo(
                    status_label="Information unavailable (no published IUCN assessment found)",
                    available=False,
                )

            assessment_id = latest.get("assessment_id")
            code = latest.get("red_list_category_code")
            year = latest.get("year_published")
            url = latest.get("url") or f"https://www.iucnredlist.org/search?query={genus}+{species}"
            trend: Optional[str] = None
            threats: List[str] = []

            if assessment_id:
                detail, _, _ = self.http.get_json(
                    cache_key=f"iucn:assessment:{assessment_id}",
                    source="IUCN Red List API v4",
                    url=f"{self.BASE_URL}/assessments/{assessment_id}",
                    headers=headers,
                )
                if isinstance(detail, dict):
                    pop_trend = detail.get("population_trend")
                    if isinstance(pop_trend, dict):
                        trend = pop_trend.get("description", {}).get("en") or pop_trend.get("code")
                    elif isinstance(pop_trend, str):
                        trend = pop_trend
                    for t in detail.get("threats") or []:
                        desc = t.get("description", {}).get("en") if isinstance(t.get("description"), dict) else None
                        if desc and desc not in threats:
                            threats.append(desc)

            return ConservationInfo(
                status_code=code,
                status_label=IUCN_CATEGORY_LABELS.get(code or "", code or "Recorded on IUCN Red List"),
                assessment_date=str(year) if year else None,
                population_trend=trend,
                threats=threats[:10],
                source_url=url,
                available=True,
            )
        except (httpx.HTTPError, ValueError):
            return ConservationInfo(
                status_label="Information unavailable (IUCN Red List query failed or unauthorized)",
                source_url="https://www.iucnredlist.org/",
                available=False,
            )
