"""Tests for both YOLO models, dynamic label reading, image validation, CLAHE, and CPU inference."""

from __future__ import annotations

from pathlib import Path
from backend.config import PROJECT_ROOT


def test_health_and_models_verified(isolated_client):
    client, _, _ = isolated_client
    h = client.get("/api/health")
    assert h.status_code == 200
    body = h.json()
    assert body["status"] == "ok"
    assert body["device"] == "cpu"
    assert body["models"]["mbari_315k_yolov8"]["exists"] is True
    assert body["models"]["marine_detection_v1"]["exists"] is True
    assert body["models"]["automatic_marine_discovery"]["downloadable"] is True

    m = client.get("/api/models")
    assert m.status_code == 200
    models = {x["id"]: x for x in m.json()["models"]}
    assert models["automatic_marine_discovery"]["is_default"] is True
    assert models["mbari_315k_yolov8"]["is_default"] is False
    assert models["marine_detection_v1"]["is_default"] is False


def test_world_vocabulary_and_legacy_models_remain_available(isolated_client):
    client, _, _ = isolated_client
    expected = {
        "Sea turtle",
        "Shark",
        "Dolphin",
        "Whale",
        "Fish",
        "Seahorse",
        "Octopus",
        "Squid",
        "Jellyfish",
        "Stingray",
        "Crab",
        "Lobster",
        "Shrimp",
        "Starfish",
        "Sea urchin",
        "Eel",
        "Coral",
    }

    automatic = client.get("/api/models/automatic_marine_discovery/labels?limit=100")
    general = client.get("/api/models/general_marine_animals/labels?limit=100")
    assert automatic.status_code == 200
    assert general.status_code == 200
    assert set(automatic.json()["labels"]) == expected
    assert set(general.json()["labels"]) == expected

    legacy = client.get("/api/models/mbari_315k_yolov8/labels?limit=500")
    assert legacy.status_code == 200
    assert legacy.json()["total_classes"] == 499


def test_dynamic_labels_for_both_models(isolated_client):
    client, _, _ = isolated_client
    r_mbari = client.get("/api/models/mbari_315k_yolov8/labels?limit=500")
    assert r_mbari.status_code == 200
    assert r_mbari.json()["total_classes"] == 499
    assert "Enteroctopus dofleini" in r_mbari.json()["labels"]

    r_custom = client.get("/api/models/marine_detection_v1/labels")
    assert r_custom.status_code == 200
    assert r_custom.json()["total_classes"] == 2
    assert set(r_custom.json()["labels"]) == {"Deepsea Sole", "Sea Urchin"}


def test_real_image_inference_both_models_and_enhancement(isolated_client):
    client, storage_dir, _ = isolated_client
    sample_img = PROJECT_ROOT / "datasets" / "raw" / "octopus_sample.png"
    assert sample_img.is_file()

    # 1. Default MBARI model + CLAHE enhancement
    with sample_img.open("rb") as f:
        resp = client.post(
            "/api/analyze/image",
            files={"file": ("octopus_sample.png", f, "image/png")},
            data={
                "model_id": "mbari_315k_yolov8",
                "confidence_threshold": "0.25",
                "enhance": "true",
                "color_correction": "true",
            },
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["model_id"] == "mbari_315k_yolov8"
    assert data["detection_count"] >= 1
    assert data["enhancement_applied"] is True
    assert data["enhanced_url"] is not None
    assert "not unaltered scientific evidence" in (data["enhancement_disclaimer"] or "").lower()

    # Confirm files exist on disk and are served via /storage
    assert client.get(data["original_url"]).status_code == 200
    assert client.get(data["annotated_url"]).status_code == 200
    assert client.get(data["enhanced_url"]).status_code == 200

    # Check taxonomic rank preservation (e.g. Sebastolobus genus, Ophiuroidea class)
    ranks_by_label = {d["raw_label"]: d["taxonomic_rank"] for d in data["detections"]}
    if "Sebastolobus" in ranks_by_label:
        assert ranks_by_label["Sebastolobus"] == "genus"
    if "Ophiuroidea" in ranks_by_label:
        assert ranks_by_label["Ophiuroidea"] == "class"

    # 2. Custom YOLO11n model
    with sample_img.open("rb") as f:
        resp_c = client.post(
            "/api/analyze/image",
            files={"file": ("octopus_sample.png", f, "image/png")},
            data={"model_id": "marine_detection_v1", "confidence_threshold": "0.25"},
        )
    assert resp_c.status_code == 200
    assert resp_c.json()["model_id"] == "marine_detection_v1"
    assert resp_c.json()["detection_count"] >= 1


def test_invalid_image_upload_rejected(isolated_client):
    client, _, _ = isolated_client
    resp = client.post(
        "/api/analyze/image",
        files={"file": ("notes.txt", b"not an image", "text/plain")},
    )
    assert resp.status_code == 400

    # Corrupt PNG bytes with .png extension
    bad_png = client.post(
        "/api/analyze/image",
        files={"file": ("broken.png", b"not actually png bytes", "image/png")},
    )
    assert bad_png.status_code == 400
