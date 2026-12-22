"""Tests for persistent Digital Marine Field Journal and PDF/CSV observation reports."""

from __future__ import annotations

from backend.config import PROJECT_ROOT
from backend.main import create_app
from backend.services.container import get_container
from fastapi.testclient import TestClient


def test_journal_persistence_across_restart_and_reports(isolated_client):
    client, _, _ = isolated_client
    sample_img = PROJECT_ROOT / "datasets" / "raw" / "octopus_sample.png"

    with sample_img.open("rb") as f:
        img_resp = client.post(
            "/api/analyze/image",
            files={"file": ("octopus_sample.png", f, "image/png")},
            data={"model_id": "mbari_315k_yolov8", "confidence_threshold": "0.25"},
        )
    assert img_resp.status_code == 200
    analysis_id = img_resp.json()["analysis_id"]

    create_resp = client.post(
        "/api/journal",
        json={
            "title": "Monterey Benthic Octopus Sighting",
            "analysis_id": analysis_id,
            "entry_type": "photo",
            "personal_notes": "Observed sheltering beside rocky outcrop.",
            "observation_location": "Test Dive Transect",
            "observation_depth_m": 320.5,
            "water_temp_c": 6.4,
            "bookmarked": True,
        },
    )
    assert create_resp.status_code == 201
    entry_id = create_resp.json()["id"]

    # Simulate application restart by clearing container singleton and creating a new app
    get_container.cache_clear()
    restarted_app = create_app()
    with TestClient(restarted_app) as new_client:
        fetched = new_client.get(f"/api/journal/{entry_id}")
        assert fetched.status_code == 200
        assert fetched.json()["title"] == "Monterey Benthic Octopus Sighting"
        assert fetched.json()["bookmarked"] is True
        assert len(fetched.json()["organisms"]) >= 1

        # Update entry
        upd = new_client.put(
            f"/api/journal/{entry_id}",
            json={"personal_notes": "Updated field note after taxonomy check.", "bookmarked": False},
        )
        assert upd.status_code == 200
        assert upd.json()["bookmarked"] is False

        # Export PDF report
        pdf_resp = new_client.get(f"/api/journal/{entry_id}/report")
        assert pdf_resp.status_code == 200
        assert pdf_resp.headers["content-type"] == "application/pdf"
        assert pdf_resp.content.startswith(b"%PDF")

        # Export CSV log
        csv_resp = new_client.get(f"/api/journal/{entry_id}/csv")
        assert csv_resp.status_code == 200
        assert "text/csv" in csv_resp.headers["content-type"]
        csv_text = csv_resp.content.decode("utf-8-sig")
        assert "Monterey Benthic Octopus Sighting" in csv_text
        assert "organism_summary" in csv_text

        # Delete entry
        del_resp = new_client.delete(f"/api/journal/{entry_id}")
        assert del_resp.status_code == 200
        assert new_client.get(f"/api/journal/{entry_id}").status_code == 404
