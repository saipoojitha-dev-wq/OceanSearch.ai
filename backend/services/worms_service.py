"""WoRMS (World Register of Marine Species) REST API integration."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote

import httpx

from backend.schemas.species import SpeciesSummaryItem
from backend.services.http_cache import CachedHttpClient

# Assists searching common names from our local AI models against WoRMS
COMMON_NAME_HINTS: Dict[str, str] = {
    "deepsea sole": "Embassichthys bathybius",
    "deep-sea sole": "Embassichthys bathybius",
    "fragile sea urchin": "Strongylocentrotus fragilis",
    "fragile pink sea urchin": "Strongylocentrotus fragilis",
    "giant pacific octopus": "Enteroctopus dofleini",
    "dover sole": "Microstomus pacificus",
    "moon jellyfish": "Aurelia aurita",
    "dumbo octopus": "Grimpoteuthis",
    "vampire squid": "Vampyroteuthis infernalis",
    "ocean sunfish": "Mola mola",
    "spotted ratfish": "Hydrolagus colliei",
    "sablefish": "Anoplopoma fimbria",
}


class WormsService:
    """Queries WoRMS REST endpoints with SQLite caching and polite retries."""

    BASE_URL = "https://www.marinespecies.org/rest"

    def __init__(self, http: CachedHttpClient) -> None:
        self.http = http

    def _safe_get(
        self,
        *,
        cache_key: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        allow_204_empty: bool = False,
    ) -> Tuple[Any, bool, str]:
        return self.http.get_json(
            cache_key=cache_key,
            source="WoRMS",
            url=f"{self.BASE_URL}/{path}",
            params=params,
            allow_204_empty=allow_204_empty,
        )

    def search_taxa(self, query: str) -> Tuple[List[SpeciesSummaryItem], bool, str]:
        """Search WoRMS by scientific name and vernacular/common name."""
        cleaned = query.strip()
        if not cleaned:
            return [], False, ""

        lower = cleaned.lower()
        search_terms = [cleaned]
        if lower in COMMON_NAME_HINTS:
            search_terms.append(COMMON_NAME_HINTS[lower])

        raw_records: List[Dict[str, Any]] = []
        any_cached = False
        retrieved_at = ""

        for term in search_terms:
            encoded = quote(term, safe="")
            # 1) Scientific name search
            try:
                sci_res, cached, ts = self._safe_get(
                    cache_key=f"worms:search:name:{term.lower()}",
                    path=f"AphiaRecordsByName/{encoded}",
                    params={"like": "true", "marine_only": "true"},
                    allow_204_empty=True,
                )
                any_cached = any_cached or cached
                retrieved_at = ts or retrieved_at
                if isinstance(sci_res, list):
                    raw_records.extend(sci_res)
            except httpx.HTTPError:
                pass

            # 2) Vernacular (common name) search
            try:
                vern_res, cached_v, ts_v = self._safe_get(
                    cache_key=f"worms:search:vern:{term.lower()}",
                    path=f"AphiaRecordsByVernacular/{encoded}",
                    params={"like": "true"},
                    allow_204_empty=True,
                )
                any_cached = any_cached or cached_v
                retrieved_at = ts_v or retrieved_at
                if isinstance(vern_res, list):
                    raw_records.extend(vern_res)
            except httpx.HTTPError:
                pass

        # Deduplicate by AphiaID, prioritizing accepted records
        by_id: Dict[int, SpeciesSummaryItem] = {}
        for rec in raw_records:
            if not isinstance(rec, dict) or not rec.get("AphiaID"):
                continue
            aphia_id = int(rec["AphiaID"])
            valid_id = rec.get("valid_AphiaID")
            target_id = int(valid_id) if valid_id else aphia_id
            sci_name = rec.get("valid_name") or rec.get("scientificname") or ""
            if not sci_name:
                continue
            lineage_parts = [
                rec.get("phylum"),
                rec.get("class"),
                rec.get("order"),
                rec.get("family"),
            ]
            lineage = " › ".join([p for p in lineage_parts if p])
            item = SpeciesSummaryItem(
                taxon_id=target_id,
                scientific_name=sci_name,
                authority=rec.get("valid_authority") or rec.get("authority"),
                rank=rec.get("rank"),
                status=rec.get("status"),
                is_marine=bool(rec.get("isMarine")) if rec.get("isMarine") is not None else None,
                classification_summary=lineage or None,
                source="WoRMS",
                source_url=rec.get("url")
                or f"https://www.marinespecies.org/aphia.php?p=taxdetails&id={target_id}",
            )
            existing = by_id.get(target_id)
            if existing is None or (rec.get("status") == "accepted" and existing.status != "accepted"):
                by_id[target_id] = item

        # Sort exact matches and accepted marine taxa first
        def _sort_key(it: SpeciesSummaryItem) -> Tuple[int, int, str]:
            exact = 0 if it.scientific_name.lower() == lower else 1
            accepted = 0 if it.status == "accepted" else 1
            return (exact, accepted, it.scientific_name)

        results = sorted(by_id.values(), key=_sort_key)[:25]
        return results, any_cached, retrieved_at

    def get_record(self, aphia_id: int) -> Tuple[Optional[Dict[str, Any]], bool, str]:
        data, cached, ts = self._safe_get(
            cache_key=f"worms:record:{aphia_id}",
            path=f"AphiaRecordByAphiaID/{aphia_id}",
            allow_204_empty=True,
        )
        return (data if isinstance(data, dict) else None), cached, ts

    def get_classification(self, aphia_id: int) -> Dict[str, Optional[str]]:
        data, _, _ = self._safe_get(
            cache_key=f"worms:class:{aphia_id}",
            path=f"AphiaClassificationByAphiaID/{aphia_id}",
            allow_204_empty=True,
        )
        ranks: Dict[str, Optional[str]] = {
            "Kingdom": None,
            "Phylum": None,
            "Class": None,
            "Order": None,
            "Family": None,
            "Genus": None,
            "Species": None,
        }
        node = data if isinstance(data, dict) else None
        while isinstance(node, dict):
            r = node.get("rank")
            s = node.get("scientificname")
            if r in ranks and s:
                ranks[r] = s
            node = node.get("child")
        return ranks

    def get_vernaculars(self, aphia_id: int) -> List[str]:
        data, _, _ = self._safe_get(
            cache_key=f"worms:vern:{aphia_id}",
            path=f"AphiaVernacularsByAphiaID/{aphia_id}",
            allow_204_empty=True,
        )
        if not isinstance(data, list):
            return []
        eng: List[str] = []
        other: List[str] = []
        for entry in data:
            if not isinstance(entry, dict):
                continue
            name = (entry.get("vernacular") or "").strip()
            if not name:
                continue
            lang = (entry.get("language_code") or "").lower()
            if lang == "eng" or (entry.get("language") or "").lower() == "english":
                if name not in eng:
                    eng.append(name)
            elif name not in other:
                other.append(name)
        return (eng + other)[:12]
