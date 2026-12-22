"""Asynchronous underwater video processing and ByteTrack multi-object tracking service."""

from __future__ import annotations

import gc
import threading
import time
import uuid
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

import cv2

from backend.config import Settings
from backend.database.repository import OceanRepository, utc_now_iso
from backend.schemas.analysis import (
    DetectedOrganism,
    TimelineObservation,
    TrackedCategorySummary,
    VideoAnalysisResponse,
    VideoJobStatusResponse,
)
from backend.schemas.common import BoundingBox
from backend.services.file_manager import FileManager
from backend.services.image_analyzer import (
    draw_detections_on_frame,
    find_conflicting_prediction_indices,
)
from backend.services.model_manager import ModelManager
from backend.services.taxonomy_mapper import interpret_label


def format_timestamp(seconds: float) -> str:
    """Format seconds as MM:SS."""
    total_sec = max(0, int(round(seconds)))
    mins, secs = divmod(total_sec, 60)
    return f"{mins:02d}:{secs:02d}"


class VideoAnalyzerService:
    """Runs CPU-friendly sampled video detection and ByteTrack tracking in background jobs."""

    def __init__(
        self,
        settings: Settings,
        repository: OceanRepository,
        file_manager: FileManager,
        model_manager: ModelManager,
    ) -> None:
        self.settings = settings
        self.repo = repository
        self.files = file_manager
        self.models = model_manager
        self._cancel_events: Dict[str, threading.Event] = {}
        self._lock = threading.Lock()

    def start_job(
        self,
        *,
        video_path: Path,
        video_rel_path: str,
        metadata: dict,
        model_id: str,
        confidence_threshold: float,
        sample_interval_sec: float,
    ) -> VideoJobStatusResponse:
        """Create a background tracking job and return initial queued status."""
        job_id = uuid.uuid4().hex
        fps = float(metadata.get("fps") or 24.0)
        total_frames = int(metadata.get("frame_count") or 0)
        duration_sec = float(metadata.get("duration_sec") or 0.0)

        # Compute sampling step bounded by max_video_sampled_frames for responsive CPU execution
        safe_interval = max(0.2, min(float(sample_interval_sec), 10.0))
        if duration_sec > 0 and (duration_sec / safe_interval) > self.settings.max_video_sampled_frames:
            safe_interval = round(duration_sec / self.settings.max_video_sampled_frames, 2)

        step = max(1, int(round(fps * safe_interval)))
        estimated_samples = max(1, (total_frames // step) + 1) if total_frames > 0 else 1

        self.repo.create_video_job(
            job_id=job_id,
            video_rel_path=video_rel_path,
            total_frames_to_process=estimated_samples,
        )

        cancel_ev = threading.Event()
        with self._lock:
            self._cancel_events[job_id] = cancel_ev

        worker = threading.Thread(
            target=self._run_job,
            kwargs={
                "job_id": job_id,
                "video_path": video_path,
                "video_rel_path": video_rel_path,
                "metadata": metadata,
                "model_id": model_id,
                "confidence_threshold": confidence_threshold,
                "sample_interval_sec": safe_interval,
                "frame_step": step,
                "estimated_samples": estimated_samples,
                "cancel_event": cancel_ev,
            },
            daemon=True,
        )
        worker.start()

        job = self.repo.get_video_job(job_id)
        assert job is not None
        return VideoJobStatusResponse(**job)

    def get_job_status(self, job_id: str) -> Optional[VideoJobStatusResponse]:
        job = self.repo.get_video_job(job_id)
        return VideoJobStatusResponse(**job) if job else None

    def cancel_job(self, job_id: str) -> Optional[VideoJobStatusResponse]:
        with self._lock:
            ev = self._cancel_events.get(job_id)
        if ev is not None:
            ev.set()
        job = self.repo.get_video_job(job_id)
        if not job:
            return None
        if job["status"] in {"queued", "processing"}:
            self.repo.update_video_job(
                job_id,
                status="cancelled",
                current_stage="Cancelled by user",
            )
        updated = self.repo.get_video_job(job_id)
        assert updated is not None
        return VideoJobStatusResponse(**updated)

    def _open_annotated_writer(
        self, job_id: str, out_fps: float, width: int, height: int
    ) -> Tuple[Optional[cv2.VideoWriter], Optional[Path], Optional[str]]:
        """Attempt browser-friendly video codec encoding when supported locally."""
        candidates = [
            ("avc1", ".mp4", "H.264 (avc1)"),
            ("VP80", ".webm", "WebM VP8"),
            ("mp4v", ".mp4", "MPEG-4 (mp4v)"),
        ]
        for fourcc_str, ext, codec_label in candidates:
            out_path = self.settings.annotated_dir / f"{job_id}_annotated{ext}"
            writer = cv2.VideoWriter(
                str(out_path),
                cv2.VideoWriter_fourcc(*fourcc_str),
                out_fps,
                (width, height),
            )
            if writer.isOpened():
                return writer, out_path, codec_label
            writer.release()
            if out_path.exists():
                out_path.unlink(missing_ok=True)
        return None, None, None

    def _run_job(
        self,
        *,
        job_id: str,
        video_path: Path,
        video_rel_path: str,
        metadata: dict,
        model_id: str,
        confidence_threshold: float,
        sample_interval_sec: float,
        frame_step: int,
        estimated_samples: int,
        cancel_event: threading.Event,
    ) -> None:
        start_wall = time.perf_counter()
        cap: Optional[cv2.VideoCapture] = None
        writer: Optional[cv2.VideoWriter] = None
        annotated_video_path: Optional[Path] = None
        annotated_codec: Optional[str] = None
        track_model = None

        try:
            self.repo.update_video_job(
                job_id,
                status="processing",
                progress=2.0,
                current_stage="Initializing YOLO + ByteTrack tracker",
            )

            # Dedicated model instance keeps ByteTrack predictor state isolated per job
            track_model, spec = self.models.create_tracking_model(model_id)
            device = self.models.resolve_device()

            cap = cv2.VideoCapture(str(video_path))
            if not cap.isOpened():
                raise RuntimeError("Could not reopen uploaded video for frame extraction.")

            fps = float(metadata.get("fps") or cap.get(cv2.CAP_PROP_FPS) or 24.0)
            width = int(metadata.get("width") or cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 640)
            height = int(metadata.get("height") or cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 360)
            total_frames = int(metadata.get("frame_count") or cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            duration_sec = float(metadata.get("duration_sec") or (total_frames / fps if fps > 0 else 0.0))

            out_fps = max(1.0, round(1.0 / sample_interval_sec, 2))
            writer, annotated_video_path, annotated_codec = self._open_annotated_writer(
                job_id, out_fps, width, height
            )

            per_frame_counts: Dict[str, int] = defaultdict(int)
            track_ids_by_label: Dict[str, Set[int]] = defaultdict(set)
            max_conf_by_label: Dict[str, float] = defaultdict(float)
            first_seen_by_label: Dict[str, float] = {}
            last_seen_by_label: Dict[str, float] = {}
            best_conf_by_track: Dict[Tuple[str, int], float] = {}
            seen_labels: Set[str] = set()
            seen_track_keys: Set[Tuple[str, int]] = set()

            timeline: List[TimelineObservation] = []
            snapshots: List[str] = []
            frames_sampled = 0
            frame_idx = 0
            max_snapshots = 30

            while True:
                if cancel_event.is_set():
                    self.repo.update_video_job(
                        job_id,
                        status="cancelled",
                        current_stage="Cancelled during video analysis",
                    )
                    return

                ok, frame = cap.read()
                if not ok:
                    break

                if frame_idx % frame_step != 0:
                    frame_idx += 1
                    continue

                timestamp_sec = round(frame_idx / fps, 2) if fps > 0 else float(frames_sampled)
                ts_formatted = format_timestamp(timestamp_sec)

                results = track_model.track(
                    source=frame,
                    persist=True,
                    tracker="bytetrack.yaml",
                    conf=confidence_threshold,
                    imgsz=self.settings.inference_imgsz,
                    device=device,
                    verbose=False,
                )

                frame_detections: List[DetectedOrganism] = []
                if results:
                    res = results[0]
                    boxes = res.boxes
                    ids = boxes.id.tolist() if boxes.id is not None else [None] * len(boxes)
                    predictions = [
                        (
                            str(track_model.names[int(box.cls.item())]),
                            tuple(float(value) for value in box.xyxy[0].tolist()),
                        )
                        for box in boxes
                    ]
                    conflicting_labels = find_conflicting_prediction_indices(predictions)

                    for b_idx, (box, raw_tid) in enumerate(zip(boxes, ids)):
                        cls_idx = int(box.cls.item())
                        raw_label = str(track_model.names[cls_idx])
                        conf = round(float(box.conf.item()), 4)
                        x1, y1, x2, y2 = [round(float(v), 2) for v in box.xyxy[0].tolist()]
                        tid = int(raw_tid) if raw_tid is not None else None

                        taxon = interpret_label(raw_label, spec.id)
                        low_confidence = conf < self.settings.uncertain_confidence_threshold
                        conflict_labels = conflicting_labels.get(b_idx, set())
                        uncertain = low_confidence or bool(conflict_labels)
                        notes = [taxon.provenance_note] if taxon.provenance_note else []
                        if low_confidence:
                            notes.append("Detection confidence is below the uncertainty threshold.")
                        if conflict_labels:
                            alternatives = ", ".join(sorted({raw_label, *conflict_labels}))
                            notes.append(
                                "Overlapping detections from the same model proposed conflicting "
                                f"categories ({alternatives}); neither label was selected."
                            )

                        det = DetectedOrganism(
                            detection_id=f"{job_id}_{frame_idx}_{b_idx}",
                            raw_label=raw_label,
                            common_name=taxon.common_name,
                            scientific_name=taxon.scientific_name,
                            taxonomic_rank=taxon.taxonomic_rank,
                            category=taxon.category,
                            is_biological=taxon.is_biological,
                            confidence=conf,
                            uncertain=uncertain,
                            identification_note=" ".join(notes),
                            taxon_query=taxon.taxon_query,
                            bbox=BoundingBox(x1=x1, y1=y1, x2=x2, y2=y2),
                            track_id=tid,
                        )
                        frame_detections.append(det)

                        per_frame_counts[raw_label] += 1
                        if tid is not None:
                            track_ids_by_label[raw_label].add(tid)
                        if conf > max_conf_by_label[raw_label]:
                            max_conf_by_label[raw_label] = conf
                        if raw_label not in first_seen_by_label:
                            first_seen_by_label[raw_label] = timestamp_sec
                        last_seen_by_label[raw_label] = timestamp_sec

                        # Decide whether this event warrants a timeline entry & snapshot
                        is_first_label = raw_label not in seen_labels
                        track_key = (raw_label, tid) if tid is not None else None
                        is_new_track = track_key is not None and track_key not in seen_track_keys
                        is_peak_update = (
                            track_key is not None
                            and conf >= best_conf_by_track.get(track_key, 0.0) + 0.14
                        )

                        if is_first_label or is_new_track or is_peak_update:
                            seen_labels.add(raw_label)
                            if track_key is not None:
                                seen_track_keys.add(track_key)
                                best_conf_by_track[track_key] = max(
                                    conf, best_conf_by_track.get(track_key, 0.0)
                                )

                            event_type = (
                                "first_appearance"
                                if is_first_label
                                else "new_track"
                                if is_new_track
                                else "observation_update"
                            )
                            display = taxon.common_name or taxon.scientific_name or raw_label
                            uncertainty_note = (
                                " Conflicting labels; verify the animal category."
                                if conflict_labels
                                else " Identification is uncertain."
                                if uncertain
                                else ""
                            )
                            if is_first_label:
                                desc = f"First observation of {display} ({conf:.0%} confidence).{uncertainty_note}"
                            elif is_new_track:
                                desc = f"New tracked trajectory #{tid} recorded for {display} ({conf:.0%}).{uncertainty_note}"
                            else:
                                desc = f"Clearer frame captured for {display} track #{tid} ({conf:.0%}).{uncertainty_note}"

                            snap_url: Optional[str] = None
                            if len(snapshots) < max_snapshots:
                                snap_file = (
                                    self.settings.snapshots_dir
                                    / f"{job_id}_f{frame_idx}_t{int(timestamp_sec * 1000)}.jpg"
                                )
                                annotated_snap = draw_detections_on_frame(frame, frame_detections)
                                cv2.imwrite(str(snap_file), annotated_snap)
                                snap_rel = self.files.to_relative_path(snap_file)
                                snap_url = self.files.to_public_url(snap_rel)
                                if snap_url:
                                    snapshots.append(snap_url)

                            timeline.append(
                                TimelineObservation(
                                    observation_id=f"{job_id}_obs_{len(timeline) + 1}",
                                    timestamp_sec=timestamp_sec,
                                    timestamp_formatted=ts_formatted,
                                    frame_index=frame_idx,
                                    snapshot_url=snap_url,
                                    raw_label=raw_label,
                                    common_name=taxon.common_name,
                                    scientific_name=taxon.scientific_name,
                                    taxonomic_rank=taxon.taxonomic_rank,
                                    category=taxon.category,
                                    is_biological=taxon.is_biological,
                                    confidence=conf,
                                    uncertain=uncertain,
                                    track_id=tid,
                                    event_type=event_type,
                                    description=desc,
                                    taxon_query=taxon.taxon_query,
                                )
                            )

                if writer is not None:
                    annotated_frame = (
                        draw_detections_on_frame(frame, frame_detections)
                        if frame_detections
                        else frame
                    )
                    writer.write(annotated_frame)

                frames_sampled += 1
                pct = min(96.0, round((frames_sampled / max(estimated_samples, 1)) * 92.0 + 4.0, 1))
                self.repo.update_video_job(
                    job_id,
                    progress=pct,
                    frames_processed=frames_sampled,
                    total_frames_to_process=max(estimated_samples, frames_sampled),
                    current_stage=f"Tracking frame {frames_sampled} ({ts_formatted})",
                )
                frame_idx += 1

            # Finalize writer and verify annotated video readability
            annotated_video_url: Optional[str] = None
            annotated_video_note: Optional[str] = None
            if writer is not None:
                writer.release()
                writer = None
            if annotated_video_path is not None and annotated_video_path.is_file():
                check_cap = cv2.VideoCapture(str(annotated_video_path))
                ok_vid, _ = check_cap.read()
                check_cap.release()
                if ok_vid and annotated_video_path.stat().st_size > 0:
                    rel_vid = self.files.to_relative_path(annotated_video_path)
                    annotated_video_url = self.files.to_public_url(rel_vid)
                else:
                    annotated_video_path.unlink(missing_ok=True)
                    annotated_codec = None
                    annotated_video_note = (
                        "Annotated video export skipped because local OpenCV video encoder "
                        "produced an unreadable stream."
                    )
            else:
                annotated_video_note = (
                    "Annotated video export unavailable with current local OpenCV codecs."
                )

            categories: List[TrackedCategorySummary] = []
            for raw_label, frame_hits in sorted(
                per_frame_counts.items(), key=lambda kv: -kv[1]
            ):
                taxon = interpret_label(raw_label, spec.id)
                tids = sorted(track_ids_by_label.get(raw_label, set()))
                categories.append(
                    TrackedCategorySummary(
                        raw_label=raw_label,
                        common_name=taxon.common_name,
                        scientific_name=taxon.scientific_name,
                        taxonomic_rank=taxon.taxonomic_rank,
                        category=taxon.category,
                        is_biological=taxon.is_biological,
                        per_frame_detections=frame_hits,
                        estimated_track_count=len(tids),
                        track_ids=tids,
                        max_confidence=round(max_conf_by_label[raw_label], 4),
                        first_seen_sec=first_seen_by_label[raw_label],
                        last_seen_sec=last_seen_by_label[raw_label],
                        taxon_query=taxon.taxon_query,
                    )
                )

            total_frame_dets = sum(c.per_frame_detections for c in categories)
            total_est_tracks = sum(c.estimated_track_count for c in categories)
            bio_cats = [c for c in categories if c.is_biological]

            if not categories:
                obs_summary = (
                    f"Analysed {frames_sampled} sampled frame(s) across {duration_sec:.1f}s "
                    f"using {spec.name} at {confidence_threshold:.0%} confidence. "
                    "No supported marine organisms were confidently detected."
                )
            else:
                names = ", ".join(
                    c.common_name or c.scientific_name or c.raw_label for c in bio_cats[:5]
                ) or "non-organism features only"
                obs_summary = (
                    f"Analysed {frames_sampled} sampled frame(s) over {duration_sec:.1f}s "
                    f"with {spec.name} + ByteTrack: recorded {total_frame_dets} per-frame detection(s) "
                    f"across {total_est_tracks} estimated track(s) ({names})."
                )

            counting_methodology = (
                "Per-frame detections count total bounding boxes across sampled frames (not unique animals). "
                "Estimated tracks come from ByteTrack IDs across sampled intervals and may split/merge "
                "under occlusion or ROV camera motion. True biological population counts cannot be inferred reliably."
            )

            elapsed_ms = round((time.perf_counter() - start_wall) * 1000.0, 2)
            analysis_id = uuid.uuid4().hex
            created_at = utc_now_iso()

            result_obj = VideoAnalysisResponse(
                analysis_id=analysis_id,
                job_id=job_id,
                model_id=spec.id,
                model_name=spec.name,
                device_used=device,
                confidence_threshold=confidence_threshold,
                sample_interval_sec=sample_interval_sec,
                duration_sec=duration_sec,
                fps=fps,
                video_width=width,
                video_height=height,
                frames_sampled=frames_sampled,
                processing_time_ms=elapsed_ms,
                original_video_url=self.files.to_public_url(video_rel_path) or "",
                annotated_video_url=annotated_video_url,
                annotated_video_codec=annotated_codec,
                annotated_video_note=annotated_video_note,
                total_frame_detections=total_frame_dets,
                total_estimated_tracks=total_est_tracks,
                counting_methodology=counting_methodology,
                observation_summary=obs_summary,
                categories=categories,
                timeline=timeline,
                snapshots=snapshots,
                created_at=created_at,
            )

            annotated_rel = (
                self.files.to_relative_path(annotated_video_path)
                if annotated_video_url and annotated_video_path
                else None
            )
            self.repo.save_analysis(
                analysis_id=analysis_id,
                kind="video",
                model_id=spec.id,
                model_name=spec.name,
                confidence_threshold=confidence_threshold,
                original_rel_path=video_rel_path,
                annotated_rel_path=annotated_rel,
                enhanced_rel_path=None,
                enhancement_applied=False,
                duration_sec=duration_sec,
                processing_time_ms=elapsed_ms,
                result_payload=result_obj.model_dump(),
            )
            self.repo.update_video_job(
                job_id,
                status="completed",
                progress=100.0,
                frames_processed=frames_sampled,
                total_frames_to_process=frames_sampled,
                current_stage="Completed",
                analysis_id=analysis_id,
                result_payload=result_obj.model_dump(),
            )
        except Exception as exc:
            self.repo.update_video_job(
                job_id,
                status="failed",
                current_stage="Failed",
                error_message=str(exc),
            )
        finally:
            if cap is not None:
                cap.release()
            if writer is not None:
                writer.release()
            if track_model is not None:
                del track_model
                gc.collect()
            with self._lock:
                self._cancel_events.pop(job_id, None)
