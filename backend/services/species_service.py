"""Unified Marine Encyclopedia service aggregating WoRMS, OBIS, FishBase/Wikipedia, and IUCN."""

from __future__ import annotations

from typing import List, Optional, Tuple

import httpx

from backend.database.repository import utc_now_iso
from backend.schemas.common import SourceReference
from backend.schemas.species import (
    ConservationInfo,
    SpeciesDetailResponse,
    SpeciesSearchResponse,
)
from backend.services.fishbase_service import FishBaseAndMediaService
from backend.services.iucn_service import IUCNService
from backend.services.obis_service import ObisService
from backend.services.worms_service import WormsService


class SpeciesService:
    """Orchestrates taxonomic resolution, biological dossiers, and source provenance."""

    def __init__(
        self,
        worms: WormsService,
        obis: ObisService,
        fishbase_media: FishBaseAndMediaService,
        iucn: IUCNService,
    ) -> None:
        self.worms = worms
        self.obis = obis
        self.fishbase_media = fishbase_media
        self.iucn = iucn

    def search(self, query: str) -> SpeciesSearchResponse:
        cleaned = query.strip()
        if not cleaned:
            return SpeciesSearchResponse(
                query="",
                total=0,
                results=[],
                retrieved_at=utc_now_iso(),
                warning="Enter a common or scientific marine name to search WoRMS.",
            )

        warning: Optional[str] = None
        try:
            results, cached, retrieved_at = self.worms.search_taxa(cleaned)
        except httpx.HTTPError as exc:
            return SpeciesSearchResponse(
                query=cleaned,
                total=0,
                results=[],
                retrieved_at=utc_now_iso(),
                warning=f"Scientific registry request failed ({exc}). Please try again.",
            )

        if not results:
            warning = (
                f"No marine taxonomic records matched '{cleaned}' in WoRMS. "
                "Try an accepted scientific genus/species name or broader taxonomic term."
            )

        return SpeciesSearchResponse(
            query=cleaned,
            total=len(results),
            results=results,
            cached=cached,
            retrieved_at=retrieved_at or utc_now_iso(),
            warning=warning,
        )

    def get_detail(self, taxon_id: int) -> Optional[SpeciesDetailResponse]:
        warnings: List[str] = []
        references: List[SourceReference] = []

        try:
            worms_rec, cached_w, ts_w = self.worms.get_record(taxon_id)
        except httpx.HTTPError as exc:
            worms_rec, cached_w, ts_w = None, False, utc_now_iso()
            warnings.append(f"WoRMS lookup unavailable: {exc}")

        obis_taxon = None
        cached_o = False
        ts_o = utc_now_iso()
        try:
            obis_taxon, cached_o, ts_o = self.obis.get_taxon(taxon_id)
        except httpx.HTTPError as exc:
            warnings.append(f"OBIS taxon metadata unavailable: {exc}")

        if not worms_rec and not obis_taxon:
            return None

        accepted_name = (
            (worms_rec or {}).get("valid_name")
            or (worms_rec or {}).get("scientificname")
            or (obis_taxon or {}).get("acceptedNameUsage")
            or (obis_taxon or {}).get("scientificName")
            or f"Taxon {taxon_id}"
        )
        authority = (
            (worms_rec or {}).get("valid_authority")
            or (worms_rec or {}).get("authority")
            or (obis_taxon or {}).get("scientificNameAuthorship")
        )
        rank = (worms_rec or {}).get("rank") or (obis_taxon or {}).get("taxonRank")
        status = (worms_rec or {}).get("status") or (obis_taxon or {}).get("taxonomicStatus")

        # Classification & Vernaculars
        classification = {}
        try:
            classification = self.worms.get_classification(taxon_id)
        except httpx.HTTPError:
            pass
        if not any(classification.values()) and obis_taxon:
            classification = {
                "Kingdom": obis_taxon.get("kingdom"),
                "Phylum": obis_taxon.get("phylum"),
                "Class": obis_taxon.get("class"),
                "Order": obis_taxon.get("order"),
                "Family": obis_taxon.get("family"),
                "Genus": obis_taxon.get("genus"),
                "Species": obis_taxon.get("species"),
            }

        vernaculars: List[str] = []
        try:
            vernaculars = self.worms.get_vernaculars(taxon_id)
        except httpx.HTTPError:
            pass
        if obis_taxon and isinstance(obis_taxon.get("vernacularNames"), list):
            for vn in obis_taxon["vernacularNames"]:
                if isinstance(vn, str) and vn not in vernaculars:
                    vernaculars.append(vn)

        # OBIS distribution summary & depth bounds (sample up to 100 occurrences)
        depth_range_str: Optional[str] = None
        obis_count: Optional[int] = None
        water_bodies: List[str] = []
        try:
            dist = self.obis.get_occurrences(
                aphia_id=taxon_id, scientific_name=accepted_name, limit=100
            )
            obis_count = dist.total_available
            depths = [
                d
                for r in dist.records
                for d in (r.depth_m, r.minimum_depth_m, r.maximum_depth_m)
                if d is not None and d >= 0
            ]
            if depths:
                depth_range_str = f"{min(depths):.0f} m – {max(depths):.0f} m (from sampled OBIS records)"
            for r in dist.records:
                if r.water_body and r.water_body not in water_bodies:
                    water_bodies.append(r.water_body)
        except httpx.HTTPError:
            warnings.append("OBIS distribution summary temporarily unavailable.")

        # Open summary & licensed image from Wikipedia/Wikimedia Commons
        wiki_data = self.fishbase_media.get_wikipedia_summary_and_image(accepted_name)
        extract = wiki_data.get("extract")
        image_info = wiki_data.get("image")

        is_marine = (
            bool(worms_rec["isMarine"])
            if worms_rec and worms_rec.get("isMarine") is not None
            else (obis_taxon or {}).get("is_marine")
        )
        is_brackish = (
            bool(worms_rec["isBrackish"])
            if worms_rec and worms_rec.get("isBrackish") is not None
            else (obis_taxon or {}).get("is_brackish")
        )
        is_freshwater = (
            bool(worms_rec["isFreshwater"])
            if worms_rec and worms_rec.get("isFreshwater") is not None
            else (obis_taxon or {}).get("is_freshwater")
        )

        # Build honest biological fields without inventing missing ecological facts
        env_zones = [
            name
            for flag, name in [
                (is_marine, "Marine"),
                (is_brackish, "Brackish"),
                (is_freshwater, "Freshwater"),
            ]
            if flag
        ]
        habitat_parts: List[str] = []
        if env_zones:
            habitat_parts.append(f"Confirmed aquatic zones (WoRMS/OBIS): {', '.join(env_zones)}.")
        if depth_range_str:
            habitat_parts.append(f"Observed depth span: {depth_range_str}.")
        if extract:
            habitat_parts.append(extract)
        habitat_text = " ".join(habitat_parts) if habitat_parts else "Information unavailable"

        geographical_dist = (
            f"Recorded across {obis_count:,} historical OBIS occurrences"
            + (f" (including {', '.join(water_bodies[:5])})" if water_bodies else "")
            + "."
            if obis_count and obis_count > 0
            else "Information unavailable"
        )

        # IUCN Conservation status
        conservation: ConservationInfo = self.iucn.get_conservation_status(accepted_name)
        threats_text = (
            "; ".join(conservation.threats)
            if conservation.threats
            else "Information unavailable"
        )

        # References
        retrieved_at = ts_w or ts_o or utc_now_iso()
        references.append(
            SourceReference(
                name="WoRMS — World Register of Marine Species",
                url=f"https://www.marinespecies.org/aphia.php?p=taxdetails&id={taxon_id}",
                retrieved_at=retrieved_at,
                note="Authoritative taxonomic classification and accepted scientific name.",
            )
        )
        references.append(
            SourceReference(
                name="OBIS — Ocean Biodiversity Information System",
                url=f"https://obis.org/taxon/{taxon_id}",
                retrieved_at=retrieved_at,
                note="Global historical marine occurrence records.",
            )
        )
        fb_ref = self.fishbase_media.get_fishbase_reference(
            accepted_name, classification.get("Class")
        )
        if fb_ref:
            fb_ref.retrieved_at = retrieved_at
            references.append(fb_ref)
        if wiki_data.get("wiki_url"):
            references.append(
                SourceReference(
                    name="Wikipedia Scientific Summary",
                    url=wiki_data["wiki_url"],
                    retrieved_at=wiki_data.get("retrieved_at") or retrieved_at,
                )
            )
        if conservation.source_url:
            references.append(
                SourceReference(
                    name="IUCN Red List",
                    url=conservation.source_url,
                    retrieved_at=retrieved_at,
                    note=conservation.status_label,
                )
            )

        facts: List[str] = []
        if authority:
            facts.append(f"Taxonomic authority: {authority}")
        if obis_count is not None:
            facts.append(f"Total archived OBIS occurrence records: {obis_count:,}")
        if vernaculars:
            facts.append(f"Recorded vernacular names: {', '.join(vernaculars[:5])}")

        return SpeciesDetailResponse(
            taxon_id=taxon_id,
            accepted_scientific_name=accepted_name,
            authority=authority,
            taxonomic_status=status,
            rank=rank,
            common_names=vernaculars,
            primary_common_name=vernaculars[0] if vernaculars else None,
            classification=classification,
            is_marine=is_marine,
            is_brackish=is_brackish,
            is_freshwater=is_freshwater,
            habitat=habitat_text,
            diet="Information unavailable",
            behaviour=extract if extract else "Information unavailable",
            interesting_facts=facts,
            depth_range_m=depth_range_str,
            geographical_distribution=geographical_dist,
            environmental_threats=threats_text,
            conservation=conservation,
            image=image_info,
            obis_occurrence_count=obis_count,
            references=references,
            cached=cached_w or cached_o,
            retrieved_at=retrieved_at,
            warnings=warnings,
        )
