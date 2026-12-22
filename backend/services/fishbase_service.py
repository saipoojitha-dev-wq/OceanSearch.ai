"""Permitted FishBase attribution, open Wikimedia encyclopedic summary & image licensing service."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from urllib.parse import quote

import httpx

from backend.config import Settings
from backend.schemas.common import SourceReference
from backend.schemas.species import SpeciesImageInfo
from backend.services.http_cache import CachedHttpClient


class FishBaseAndMediaService:
    """Provides verified FishBase citation metadata and open Wikipedia/Commons descriptions & licensed imagery.

    Note: Legacy dynamic FishBase REST APIs were retired in favor of rOpenSci Parquet
    archives and Cloudflare-protected fishbase.us web pages. We never scrape protected
    pages; instead we cite official FishBase records and fetch open scientific text &
    Wikimedia image license metadata when permitted.
    """

    WIKI_SUMMARY_URL = "https://en.wikipedia.org/api/rest_v1/page/summary"
    COMMONS_API_URL = "https://commons.wikimedia.org/w/api.php"

    def __init__(self, settings: Settings, http: CachedHttpClient) -> None:
        self.settings = settings
        self.http = http

    def get_fishbase_reference(
        self, scientific_name: str, taxon_class: Optional[str]
    ) -> Optional[SourceReference]:
        """Build authoritative FishBase or SeaLifeBase reference link."""
        parts = [p for p in scientific_name.strip().split() if p]
        if len(parts) < 2:
            return None

        genus, species = parts[0], parts[1]
        is_fish = (taxon_class or "").lower() in {
            "actinopterygii",
            "teleostei",
            "elasmobranchii",
            "holocephali",
            "myxini",
            "petromyzonti",
        }
        if is_fish:
            return SourceReference(
                name="FishBase",
                url=f"https://www.fishbase.se/summary/{genus}-{species}.html",
                note=(
                    "Authoritative fish biology catalog. Programmatic snapshots available via "
                    "rOpenSci/cboettig FishBase Parquet archive."
                ),
            )
        return SourceReference(
            name="SeaLifeBase",
            url=f"https://www.sealifebase.ca/summary/{genus}-{species}.html",
            note="Companion non-fish marine life catalog.",
        )

    def get_wikipedia_summary_and_image(
        self, scientific_name: str
    ) -> Dict[str, Any]:
        """Retrieve open Wikipedia extract and Wikimedia Commons image license metadata."""
        slug = quote(scientific_name.strip().replace(" ", "_"), safe="")
        if not slug:
            return {"extract": None, "image": None, "wiki_url": None}

        try:
            summary, _, retrieved_at = self.http.get_json(
                cache_key=f"wiki:summary:{scientific_name.lower()}",
                source="Wikipedia REST API",
                url=f"{self.WIKI_SUMMARY_URL}/{slug}",
            )
        except httpx.HTTPError:
            return {"extract": None, "image": None, "wiki_url": None}

        if not isinstance(summary, dict) or summary.get("type") == "disambiguation":
            return {"extract": None, "image": None, "wiki_url": None}

        extract = summary.get("extract")
        wiki_url = (
            summary.get("content_urls", {}).get("desktop", {}).get("page")
            if isinstance(summary.get("content_urls"), dict)
            else None
        )

        image_info: Optional[SpeciesImageInfo] = None
        orig_img = summary.get("originalimage") or summary.get("thumbnail")
        if isinstance(orig_img, dict) and orig_img.get("source"):
            img_url = orig_img["source"]
            # Attempt to retrieve license metadata from Wikimedia Commons filename
            filename = img_url.split("?")[0].rsplit("/", 1)[-1]
            license_str = "Wikimedia Commons (see source link for exact license)"
            attribution_str = "Wikimedia Commons contributor"
            commons_url = f"https://commons.wikimedia.org/wiki/File:{quote(filename)}"
            try:
                meta, _, _ = self.http.get_json(
                    cache_key=f"commons:file:{filename}",
                    source="Wikimedia Commons",
                    url=self.COMMONS_API_URL,
                    params={
                        "action": "query",
                        "titles": f"File:{filename}",
                        "prop": "imageinfo",
                        "iiprop": "extmetadata|url",
                        "format": "json",
                    },
                )
                pages = meta.get("query", {}).get("pages", {}) if isinstance(meta, dict) else {}
                for page in pages.values():
                    infos = page.get("imageinfo") or []
                    if infos:
                        ext = infos[0].get("extmetadata") or {}
                        lic = ext.get("LicenseShortName", {}).get("value")
                        artist = ext.get("Artist", {}).get("value")
                        if lic:
                            license_str = lic
                        if artist:
                            # Strip basic HTML tags from artist field safely
                            import re

                            clean_artist = re.sub(r"<[^>]+>", "", artist).strip()
                            if clean_artist:
                                attribution_str = clean_artist[:140]
                        if infos[0].get("descriptionurl"):
                            commons_url = infos[0]["descriptionurl"]
                        break
            except httpx.HTTPError:
                pass

            image_info = SpeciesImageInfo(
                url=img_url,
                title=summary.get("title") or scientific_name,
                license=license_str,
                attribution=attribution_str,
                source_url=commons_url,
            )

        return {
            "extract": extract,
            "image": image_info,
            "wiki_url": wiki_url,
            "retrieved_at": retrieved_at,
        }
