"""Image & Video analysis and job management endpoints."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from backend.schemas.analysis import ImageAnalysisResponse, VideoJobStatusResponse
from backend.services.container import get_container

router = APIRouter(prefix="/api", tags=["analysis"])


@router.post("/analyze/image", response_model=ImageAnalysisResponse)
async def analyze_image(
    file: UploadFile = File(...),
    model_id: str = Form(default="automatic_marine_discovery"),
    confidence_threshold: float = Form(default=0.25, ge=0.05, le=0.95),
    enhance: bool = Form(default=False),
    color_correction: bool = Form(default=True),
    run_on_enhanced: bool = Form(default=False),
    classify_species: bool = Form(default=False),
) -> ImageAnalysisResponse:
    """Validate an uploaded underwater photo and run real YOLO marine detection."""
    c = get_container()
    try:
        c.model_manager.get_model_spec(model_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    original_path, original_rel_path, width, height = await c.file_manager.save_validated_image(file)
    try:
        return c.image_analyzer.analyze(
            original_path=original_path,
            original_rel_path=original_rel_path,
            width=width,
            height=height,
            model_id=model_id,
            confidence_threshold=float(confidence_threshold),
            enhance=bool(enhance),
            color_correction=bool(color_correction),
            run_on_enhanced=bool(run_on_enhanced),
            classify_species=bool(classify_species),
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Image analysis failed: {exc}") from exc


@router.post("/analyze/video", response_model=VideoJobStatusResponse, status_code=202)
async def analyze_video(
    file: UploadFile = File(...),
    model_id: str = Form(default="automatic_marine_discovery"),
    confidence_threshold: float = Form(default=0.25, ge=0.05, le=0.95),
    sample_interval_sec: float = Form(default=1.0, ge=0.2, le=10.0),
    max_duration_override: Optional[int] = Form(default=None),
) -> VideoJobStatusResponse:
    """Validate an uploaded underwater video and launch an asynchronous ByteTrack tracking job."""
    c = get_container()
    try:
        c.model_manager.get_model_spec(model_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    video_path, video_rel_path, metadata = await c.file_manager.save_validated_video(
        file, max_duration_override=max_duration_override
    )
    return c.video_analyzer.start_job(
        video_path=video_path,
        video_rel_path=video_rel_path,
        metadata=metadata,
        model_id=model_id,
        confidence_threshold=float(confidence_threshold),
        sample_interval_sec=float(sample_interval_sec),
    )


@router.get("/jobs/{job_id}", response_model=VideoJobStatusResponse)
def get_video_job_status(job_id: str) -> VideoJobStatusResponse:
    """Poll progress and results of a background video tracking job."""
    c = get_container()
    status = c.video_analyzer.get_job_status(job_id)
    if not status:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    return status


@router.post("/jobs/{job_id}/cancel", response_model=VideoJobStatusResponse)
def cancel_video_job(job_id: str) -> VideoJobStatusResponse:
    """Cancel a running or queued video analysis job."""
    c = get_container()
    status = c.video_analyzer.cancel_job(job_id)
    if not status:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    return status


@router.get("/analyses/{analysis_id}")
def get_analysis_record(analysis_id: str) -> dict:
    """Retrieve a previously stored image or video analysis payload."""
    c = get_container()
    record = c.repository.get_analysis(analysis_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Analysis '{analysis_id}' not found.")
    return record
