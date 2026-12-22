"""Tests for the Marine AI Assistant (local deterministic mode + Gemini consent boundary)."""

from __future__ import annotations

import types
import sys

from fastapi import HTTPException
import pytest

from backend.config import PROJECT_ROOT
from backend.services.container import get_container
from backend.tests.test_species_and_atlas import _mock_transport


def test_local_assistant_query_mode_and_path_safety(isolated_client):
    client, _, _ = isolated_client
    c = get_container()
    c.http_client.transport = _mock_transport()

    # Path traversal guard check
    with pytest.raises(HTTPException) as exc_info:
        c.file_manager.resolve_storage_path("../../secrets.txt")
    assert exc_info.value.status_code == 400

    sample_img = PROJECT_ROOT / "datasets" / "raw" / "octopus_sample.png"
    with sample_img.open("rb") as f:
        img_resp = client.post(
            "/api/analyze/image",
            files={"file": ("octopus_sample.png", f, "image/png")},
            data={"model_id": "mbari_315k_yolov8", "confidence_threshold": "0.25"},
        )
    analysis_id = img_resp.json()["analysis_id"]

    chat1 = client.post(
        "/api/chat",
        json={
            "question": "What animals appeared in this photo?",
            "analysis_id": analysis_id,
        },
    )
    assert chat1.status_code == 200
    body1 = chat1.json()
    assert body1["mode"] == "local_deterministic_non_generative"
    assert body1["external_media_shared"] is False
    assert "Enteroctopus dofleini" in body1["answer"] or "Giant Pacific Octopus" in body1["answer"]

    chat2 = client.post(
        "/api/chat",
        json={
            "question": "Which species had the highest confidence?",
            "analysis_id": analysis_id,
        },
    )
    assert chat2.status_code == 200
    assert "highest-confidence detection" in chat2.json()["answer"].lower()


def test_gemini_mode_respects_media_consent(isolated_client, monkeypatch):
    client, _, _ = isolated_client
    c = get_container()
    c.http_client.transport = _mock_transport()
    c.settings.gemini_api_key = "test-key-not-real"
    c.settings.gemini_model = "gemini-2.5-flash"

    captured_contents = []

    class FakeModels:
        def generate_content(self, model, contents):
            captured_contents.append((model, list(contents)))
            return types.SimpleNamespace(text="Grounded Gemini marine summary.")

    class FakeClient:
        def __init__(self, api_key=None):
            self.models = FakeModels()

    import google.genai as genai_mod

    monkeypatch.setattr(genai_mod, "Client", FakeClient)

    sample_img = PROJECT_ROOT / "datasets" / "raw" / "octopus_sample.png"
    with sample_img.open("rb") as f:
        img_resp = client.post(
            "/api/analyze/image",
            files={"file": ("octopus_sample.png", f, "image/png")},
            data={"model_id": "mbari_315k_yolov8", "confidence_threshold": "0.25"},
        )
    analysis_id = img_resp.json()["analysis_id"]

    # 1. Without consent -> no PIL image sent externally
    resp_no_consent = client.post(
        "/api/chat",
        json={
            "question": "Summarise this expedition",
            "analysis_id": analysis_id,
            "allow_external_media_upload": False,
        },
    )
    assert resp_no_consent.status_code == 200
    assert resp_no_consent.json()["mode"] == "gemini_generative"
    assert resp_no_consent.json()["external_media_shared"] is False
    assert resp_no_consent.json()["requires_media_consent"] is True
    assert all(isinstance(item, str) for item in captured_contents[-1][1])
    prompt = captured_contents[-1][1][0]
    assert "general-knowledge questions across topics" in prompt
    assert "footage-specific claims only on the provided detection evidence" in prompt

    # 2. With consent -> image attached
    resp_consented = client.post(
        "/api/chat",
        json={
            "question": "Summarise this expedition",
            "analysis_id": analysis_id,
            "allow_external_media_upload": True,
        },
    )
    assert resp_consented.status_code == 200
    assert resp_consented.json()["external_media_shared"] is True
    assert any(not isinstance(item, str) for item in captured_contents[-1][1])
