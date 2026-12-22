"""Tests for Marine Encyclopedia & Ocean Atlas with deterministic mocked scientific HTTP transport."""

from __future__ import annotations

import json
import httpx

from backend.services.container import get_container


def _mock_transport() -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "marinespecies.org/rest/AphiaRecordsByName" in url:
            return httpx.Response(
                200,
                json=[
                    {
                        "AphiaID": 342305,
                        "scientificname": "Enteroctopus dofleini",
                        "authority": "(Wülker, 1910)",
                        "status": "accepted",
                        "rank": "Species",
                        "isMarine": 1,
                        "phylum": "Mollusca",
                        "class": "Cephalopoda",
                        "order": "Octopoda",
                        "family": "Enteroctopodidae",
                    }
                ],
            )
        if "marinespecies.org/rest/AphiaRecordsByVernacular" in url:
            return httpx.Response(204)
        if "marinespecies.org/rest/AphiaRecordByAphiaID/342305" in url:
            return httpx.Response(
                200,
                json={
                    "AphiaID": 342305,
                    "scientificname": "Enteroctopus dofleini",
                    "valid_name": "Enteroctopus dofleini",
                    "valid_authority": "(Wülker, 1910)",
                    "status": "accepted",
                    "rank": "Species",
                    "isMarine": 1,
                    "isBrackish": 0,
                    "isFreshwater": 0,
                },
            )
        if "marinespecies.org/rest/AphiaClassificationByAphiaID/342305" in url:
            return httpx.Response(
                200,
                json={
                    "rank": "Kingdom",
                    "scientificname": "Animalia",
                    "child": {
                        "rank": "Phylum",
                        "scientificname": "Mollusca",
                        "child": {
                            "rank": "Class",
                            "scientificname": "Cephalopoda",
                            "child": {
                                "rank": "Order",
                                "scientificname": "Octopoda",
                                "child": {
                                    "rank": "Family",
                                    "scientificname": "Enteroctopodidae",
                                    "child": {
                                        "rank": "Genus",
                                        "scientificname": "Enteroctopus",
                                        "child": {
                                            "rank": "Species",
                                            "scientificname": "Enteroctopus dofleini",
                                        },
                                    },
                                },
                            },
                        },
                    },
                },
            )
        if "marinespecies.org/rest/AphiaVernacularsByAphiaID/342305" in url:
            return httpx.Response(
                200,
                json=[{"vernacular": "Giant Pacific Octopus", "language_code": "eng"}],
            )
        if "api.obis.org/v3/taxon/342305" in url:
            return httpx.Response(
                200,
                json={"total": 1, "results": [{"taxonID": 342305, "scientificName": "Enteroctopus dofleini", "is_marine": True}]},
            )
        if "api.obis.org/v3/occurrence" in url:
            return httpx.Response(
                200,
                json={
                    "total": 3,
                    "results": [
                        {
                            "id": "occ-1",
                            "scientificName": "Enteroctopus dofleini",
                            "aphiaID": 342305,
                            "decimalLatitude": 36.8,
                            "decimalLongitude": -121.9,
                            "depth": 240.0,
                            "eventDate": "2020-05-12",
                            "datasetName": "MBARI Benthic Survey",
                            "waterBody": "North Pacific Ocean",
                        },
                        {
                            "id": "occ-bad-null-island",
                            "scientificName": "Enteroctopus dofleini",
                            "decimalLatitude": 0.0,
                            "decimalLongitude": 0.0,
                        },
                        {
                            "id": "occ-bad-out-of-range",
                            "scientificName": "Enteroctopus dofleini",
                            "decimalLatitude": 140.0,
                            "decimalLongitude": -120.0,
                        },
                    ],
                },
            )
        if "en.wikipedia.org/api/rest_v1/page/summary" in url:
            return httpx.Response(
                200,
                json={
                    "type": "standard",
                    "title": "Giant Pacific octopus",
                    "extract": "Enteroctopus dofleini is a large benthic cephalopod inhabiting the northern Pacific.",
                    "content_urls": {"desktop": {"page": "https://en.wikipedia.org/wiki/Giant_Pacific_octopus"}},
                },
            )
        return httpx.Response(404, json={"error": "Not mocked"})

    return httpx.MockTransport(handler)


def test_species_search_detail_and_distribution_filtering(isolated_client):
    client, _, _ = isolated_client
    container = get_container()
    container.http_client.transport = _mock_transport()

    search_resp = client.get("/api/species/search", params={"q": "Enteroctopus dofleini"})
    assert search_resp.status_code == 200
    hits = search_resp.json()["results"]
    assert len(hits) == 1
    assert hits[0]["taxon_id"] == 342305

    detail_resp = client.get("/api/species/342305")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert detail["accepted_scientific_name"] == "Enteroctopus dofleini"
    assert detail["primary_common_name"] == "Giant Pacific Octopus"
    assert detail["classification"]["Phylum"] == "Mollusca"
    assert detail["conservation"]["available"] is False
    assert "unavailable" in detail["conservation"]["status_label"].lower()

    dist_resp = client.get("/api/distribution/342305")
    assert dist_resp.status_code == 200
    dist = dist_resp.json()
    assert dist["retrieved_count"] == 3
    assert dist["plotted_count"] == 1
    assert dist["excluded_invalid_count"] == 2
    assert dist["records"][0]["latitude"] == 36.8
    assert "historical species occurrence records" in dist["scientific_disclaimer"].lower()

    # Second call should serve cleanly from SQLite cache
    dist_cached = client.get("/api/distribution/342305")
    assert dist_cached.status_code == 200
    assert dist_cached.json()["cached"] is True
