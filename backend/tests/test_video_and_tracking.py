"""Tests for underwater video processing, ByteTrack tracking, timestamps, and cancellation."""

from __future__ import annotations

import time
from pathlib import Path

import cv2

from backend.config import PROJECT_ROOT


def _create_short_test_video(dest: Path, num_frames: int = 12, fps: float = 4.0) -> Path:
    img = cv2.imread(str(PROJECT_ROOT / "datasets" / "raw" / "octopus_sample.png"))
    assert img is not None
    h, w = img.shape[:2]
    writer = cv2.VideoWriter(str(dest), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    assert writer.isOpened()
    for _ in range(num_frames):
        writer.write(img)
    writer.release()
    return dest


def test_video_tracking_and_timeline(isolated_client, tmp_path: Path):
    client, _, _ = isolated_client
    vid_path = _create_short_test_video(tmp_path / "dive_clip.mp4", num_frames=10, fps=5.0)

    with vid_path.open("rb") as f:
        start_resp = client.post(
            "/api/analyze/video",
            files={"file": ("dive_clip.mp4", f, "video/mp4")},
            data={
                "model_id": "mbari_315k_yolov8",
                "confidence_threshold": "0.25",
                "sample_interval_sec": "0.5",
            },
        )
    assert start_resp.status_code == 202
    job_id = start_resp.json()["job_id"]

    # Poll until completed
    final = None
    for _ in range(60):
        poll = client.get(f"/api/jobs/{job_id}")
        assert poll.status_code == 200
        data = poll.json()
        if data["status"] in {"completed", "failed", "cancelled"}:
            final = data
            break
        time.sleep(0.5)

    assert final is not None
    assert final["status"] == "completed", final.get("error_message")
    result = final["result"]
    assert result["frames_sampled"] >= 2
    assert result["total_frame_detections"] >= 1
    assert result["total_estimated_tracks"] >= 1
    assert "cannot be inferred reliably" in result["counting_methodology"].lower()
    assert len(result["timeline"]) >= 1
    assert len(result["snapshots"]) >= 1
    # Verify snapshot is served via /storage
    snap_resp = client.get(result["snapshots"][0])
    assert snap_resp.status_code == 200


def test_video_job_cancellation_and_invalid_upload(isolated_client, tmp_path: Path):
    client, _, _ = isolated_client
    bad_vid = client.post(
        "/api/analyze/video",
        files={"file": ("bad.mp4", b"corrupt stream", "video/mp4")},
    )
    assert bad_vid.status_code == 400

    vid_path = _create_short_test_video(tmp_path / "cancel_clip.mp4", num_frames=16, fps=4.0)
    with vid_path.open("rb") as f:
        start_resp = client.post(
            "/api/analyze/video",
            files={"file": ("cancel_clip.mp4", f, "video/mp4")},
            data={"model_id": "mbari_315k_yolov8", "sample_interval_sec": "0.25"},
        )
    assert start_resp.status_code == 202
    job_id = start_resp.json()["job_id"]

    cancel_resp = client.post(f"/api/jobs/{job_id}/cancel")
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] in {"cancelled", "completed"}
