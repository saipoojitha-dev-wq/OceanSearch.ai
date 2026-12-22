"""Digital Marine Field Journal CRUD and PDF/CSV export routes."""

from __future__ import annotations

import re
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, Response

from backend.schemas.journal import (
    JournalCreateRequest,
    JournalEntryResponse,
    JournalListResponse,
    JournalUpdateRequest,
)
from backend.services.container import get_container

router = APIRouter(prefix="/api/journal", tags=["journal"])


def _enrich_entry_urls(entry: Dict[str, Any]) -> JournalEntryResponse:
    c = get_container()
    snap_urls = [
        c.file_manager.to_public_url(s) or s for s in (entry.get("snapshots") or [])
    ]
    return JournalEntryResponse(
        id=entry["id"],
        title=entry["title"],
        analysis_id=entry.get("analysis_id"),
        entry_type=entry["entry_type"],
        original_media_path=entry.get("original_media_path"),
        annotated_media_path=entry.get("annotated_media_path"),
        original_media_url=c.file_manager.to_public_url(entry.get("original_media_path")),
        annotated_media_url=c.file_manager.to_public_url(entry.get("annotated_media_path")),
        snapshots=snap_urls,
        organisms=entry.get("organisms") or [],
        counts_summary=entry.get("counts_summary") or {},
        video_timestamps=entry.get("video_timestamps") or [],
        ai_summary=entry.get("ai_summary"),
        personal_notes=entry.get("personal_notes") or "",
        scientific_references=entry.get("scientific_references") or [],
        observation_location=entry.get("observation_location"),
        observation_depth_m=entry.get("observation_depth_m"),
        water_temp_c=entry.get("water_temp_c"),
        bookmarked=bool(entry.get("bookmarked")),
        model_used=entry.get("model_used"),
        created_at=entry["created_at"],
        updated_at=entry["updated_at"],
    )


def _safe_filename(title: str, ext: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", title.strip()).strip("_") or "oceansearch_report"
    return f"{slug[:60]}.{ext}"


@router.get("", response_model=JournalListResponse)
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    species: Optional[str] = Query(default=None),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    bookmarked_only: bool = Query(default=False),
) -> JournalListResponse:
    """List persistent Digital Marine Field Journal entries with optional filters."""
    c = get_container()
    rows = c.repository.list_journal_entries(
        search=search,
        species=species,
        date_from=date_from,
        date_to=date_to,
        bookmarked_only=bookmarked_only,
    )
    entries = [_enrich_entry_urls(r) for r in rows]
    return JournalListResponse(total=len(entries), entries=entries)


@router.post("", response_model=JournalEntryResponse, status_code=201)
def create_journal_entry(payload: JournalCreateRequest) -> JournalEntryResponse:
    """Create a persistent journal entry from an analysis_id or manual field observation."""
    c = get_container()
    entry_id = uuid.uuid4().hex

    original_media_path: Optional[str] = None
    annotated_media_path: Optional[str] = None
    snapshots: List[str] = list(payload.snapshots or [])
    organisms: List[Dict[str, Any]] = list(payload.organisms or [])
    counts_summary: Dict[str, Any] = dict(payload.counts_summary or {})
    video_timestamps: List[Dict[str, Any]] = list(payload.video_timestamps or [])
    ai_summary: Optional[str] = payload.ai_summary
    model_used: Optional[str] = None
    refs: List[Dict[str, Any]] = [r.model_dump() for r in (payload.scientific_references or [])]

    if payload.analysis_id:
        analysis = c.repository.get_analysis(payload.analysis_id)
        if not analysis:
            raise HTTPException(
                status_code=404,
                detail=f"Referenced analysis '{payload.analysis_id}' not found.",
            )
        res = analysis["result"]
        model_used = analysis.get("model_name") or analysis.get("model_id")
        original_media_path = analysis.get("original_rel_path")
        annotated_media_path = analysis.get("annotated_rel_path")

        if analysis["kind"] == "image":
            organisms = res.get("grouped_counts") or []
            counts_summary = {
                "detection_count": res.get("detection_count", 0),
                "biological_detection_count": res.get("biological_detection_count", 0),
                "uncertain_count": res.get("uncertain_count", 0),
                "confidence_threshold": res.get("confidence_threshold"),
            }
            if not ai_summary:
                ai_summary = res.get("status_message")
        else:
            organisms = res.get("categories") or []
            video_timestamps = res.get("timeline") or []
            # Convert /storage/snapshots/... URLs back into storage-relative paths
            raw_snaps = res.get("snapshots") or []
            snapshots = [s.lstrip("/").removeprefix("storage/") for s in raw_snaps]
            counts_summary = {
                "total_frame_detections": res.get("total_frame_detections", 0),
                "total_estimated_tracks": res.get("total_estimated_tracks", 0),
                "duration_sec": res.get("duration_sec"),
                "frames_sampled": res.get("frames_sampled"),
            }
            if not ai_summary:
                ai_summary = res.get("observation_summary")

        if not refs:
            refs = [
                {
                    "name": "FathomNet / MBARI Marine Detection Reference",
                    "url": "https://huggingface.co/FathomNet/MBARI-315k-yolov8",
                },
                {
                    "name": "WoRMS — World Register of Marine Species",
                    "url": "https://www.marinespecies.org/",
                },
            ]

    created = c.repository.create_journal_entry(
        {
            "id": entry_id,
            "title": payload.title.strip(),
            "analysis_id": payload.analysis_id,
            "entry_type": payload.entry_type,
            "original_media_path": original_media_path,
            "annotated_media_path": annotated_media_path,
            "snapshots": snapshots,
            "organisms": organisms,
            "counts_summary": counts_summary,
            "video_timestamps": video_timestamps,
            "ai_summary": ai_summary,
            "personal_notes": payload.personal_notes,
            "scientific_references": refs,
            "observation_location": payload.observation_location,
            "observation_depth_m": payload.observation_depth_m,
            "water_temp_c": payload.water_temp_c,
            "bookmarked": payload.bookmarked,
            "model_used": model_used,
        }
    )
    return _enrich_entry_urls(created)


@router.get("/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(entry_id: str) -> JournalEntryResponse:
    """Fetch a single Field Journal entry."""
    c = get_container()
    row = c.repository.get_journal_entry(entry_id)
    if not row:
        raise HTTPException(status_code=404, detail=f"Journal entry '{entry_id}' not found.")
    return _enrich_entry_urls(row)


@router.put("/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str, payload: JournalUpdateRequest
) -> JournalEntryResponse:
    """Update title, notes, verified environmental metadata, or bookmark status."""
    c = get_container()
    updates = payload.model_dump(exclude_unset=True)
    updated = c.repository.update_journal_entry(entry_id, updates)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Journal entry '{entry_id}' not found.")
    return _enrich_entry_urls(updated)


@router.delete("/{entry_id}")
def delete_journal_entry(entry_id: str) -> dict:
    """Delete a Field Journal entry from SQLite."""
    c = get_container()
    deleted = c.repository.delete_journal_entry(entry_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Journal entry '{entry_id}' not found.")
    return {"deleted": True, "id": entry_id}


@router.get("/{entry_id}/report")
def download_journal_pdf_report(entry_id: str) -> Response:
    """Generate and download a PDF marine observation report for a journal entry."""
    c = get_container()
    row = c.repository.get_journal_entry(entry_id)
    if not row:
        raise HTTPException(status_code=404, detail=f"Journal entry '{entry_id}' not found.")
    pdf_bytes = c.report_service.generate_pdf_bytes(row)
    filename = _safe_filename(row["title"], "pdf")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{entry_id}/csv")
def download_journal_csv_report(entry_id: str) -> Response:
    """Generate and download a CSV detection log for a journal entry."""
    c = get_container()
    row = c.repository.get_journal_entry(entry_id)
    if not row:
        raise HTTPException(status_code=404, detail=f"Journal entry '{entry_id}' not found.")
    csv_bytes = c.report_service.generate_csv_bytes(row)
    filename = _safe_filename(row["title"], "csv")
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
