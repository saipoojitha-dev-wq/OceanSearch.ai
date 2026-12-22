"""Repository layer for analyses, video jobs, journal entries, and API cache."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .db import get_connection


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


class OceanRepository:
    """Thread-safe SQLite repository encapsulating all persistent storage queries."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    # ------------------------------------------------------------------
    # Analyses
    # ------------------------------------------------------------------
    def save_analysis(
        self,
        *,
        analysis_id: str,
        kind: str,
        model_id: str,
        model_name: str,
        confidence_threshold: float,
        original_rel_path: str,
        annotated_rel_path: Optional[str],
        enhanced_rel_path: Optional[str],
        enhancement_applied: bool,
        duration_sec: Optional[float],
        processing_time_ms: Optional[float],
        result_payload: Dict[str, Any],
    ) -> None:
        now = utc_now_iso()
        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO analyses (
                    id, kind, model_id, model_name, confidence_threshold,
                    original_rel_path, annotated_rel_path, enhanced_rel_path,
                    enhancement_applied, duration_sec, processing_time_ms,
                    result_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    analysis_id,
                    kind,
                    model_id,
                    model_name,
                    confidence_threshold,
                    original_rel_path,
                    annotated_rel_path,
                    enhanced_rel_path,
                    1 if enhancement_applied else 0,
                    duration_sec,
                    processing_time_ms,
                    json.dumps(result_payload),
                    now,
                ),
            )

    def get_analysis(self, analysis_id: str) -> Optional[Dict[str, Any]]:
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT * FROM analyses WHERE id = ?", (analysis_id,)
            ).fetchone()
        if not row:
            return None
        record = dict(row)
        record["result"] = json.loads(record.pop("result_json"))
        record["enhancement_applied"] = bool(record["enhancement_applied"])
        return record

    # ------------------------------------------------------------------
    # Video Jobs
    # ------------------------------------------------------------------
    def create_video_job(
        self,
        *,
        job_id: str,
        video_rel_path: str,
        total_frames_to_process: int = 0,
    ) -> None:
        now = utc_now_iso()
        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO video_jobs (
                    job_id, status, progress, frames_processed,
                    total_frames_to_process, current_stage, video_rel_path,
                    created_at, updated_at
                ) VALUES (?, 'queued', 0.0, 0, ?, 'queued', ?, ?, ?)
                """,
                (job_id, total_frames_to_process, video_rel_path, now, now),
            )

    def update_video_job(
        self,
        job_id: str,
        *,
        status: Optional[str] = None,
        progress: Optional[float] = None,
        frames_processed: Optional[int] = None,
        total_frames_to_process: Optional[int] = None,
        current_stage: Optional[str] = None,
        analysis_id: Optional[str] = None,
        error_message: Optional[str] = None,
        result_payload: Optional[Dict[str, Any]] = None,
    ) -> None:
        updates: List[str] = ["updated_at = ?"]
        params: List[Any] = [utc_now_iso()]

        field_map = {
            "status": status,
            "progress": progress,
            "frames_processed": frames_processed,
            "total_frames_to_process": total_frames_to_process,
            "current_stage": current_stage,
            "analysis_id": analysis_id,
            "error_message": error_message,
        }
        for col, val in field_map.items():
            if val is not None:
                updates.append(f"{col} = ?")
                params.append(val)

        if result_payload is not None:
            updates.append("result_json = ?")
            params.append(json.dumps(result_payload))

        params.append(job_id)
        sql = f"UPDATE video_jobs SET {', '.join(updates)} WHERE job_id = ?"
        with get_connection(self.db_path) as conn:
            conn.execute(sql, tuple(params))

    def get_video_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT * FROM video_jobs WHERE job_id = ?", (job_id,)
            ).fetchone()
        if not row:
            return None
        record = dict(row)
        raw_result = record.pop("result_json")
        record["result"] = json.loads(raw_result) if raw_result else None
        return record

    # ------------------------------------------------------------------
    # Digital Marine Field Journal
    # ------------------------------------------------------------------
    def _decode_journal_row(self, row: Any) -> Dict[str, Any]:
        item = dict(row)
        item["snapshots"] = json.loads(item.pop("snapshots_json") or "[]")
        item["organisms"] = json.loads(item.pop("organisms_json") or "[]")
        item["counts_summary"] = json.loads(item.pop("counts_summary_json") or "{}")
        item["video_timestamps"] = json.loads(item.pop("video_timestamps_json") or "[]")
        item["scientific_references"] = json.loads(
            item.pop("scientific_references_json") or "[]"
        )
        item["bookmarked"] = bool(item["bookmarked"])
        return item

    def create_journal_entry(self, entry: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO journal_entries (
                    id, title, analysis_id, entry_type,
                    original_media_path, annotated_media_path,
                    snapshots_json, organisms_json, counts_summary_json,
                    video_timestamps_json, ai_summary, personal_notes,
                    scientific_references_json, observation_location,
                    observation_depth_m, water_temp_c, bookmarked,
                    model_used, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entry["id"],
                    entry["title"],
                    entry.get("analysis_id"),
                    entry["entry_type"],
                    entry.get("original_media_path"),
                    entry.get("annotated_media_path"),
                    json.dumps(entry.get("snapshots", [])),
                    json.dumps(entry.get("organisms", [])),
                    json.dumps(entry.get("counts_summary", {})),
                    json.dumps(entry.get("video_timestamps", [])),
                    entry.get("ai_summary"),
                    entry.get("personal_notes", ""),
                    json.dumps(entry.get("scientific_references", [])),
                    entry.get("observation_location"),
                    entry.get("observation_depth_m"),
                    entry.get("water_temp_c"),
                    1 if entry.get("bookmarked", False) else 0,
                    entry.get("model_used"),
                    now,
                    now,
                ),
            )
        created = self.get_journal_entry(entry["id"])
        assert created is not None
        return created

    def list_journal_entries(
        self,
        *,
        search: Optional[str] = None,
        species: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        bookmarked_only: bool = False,
    ) -> List[Dict[str, Any]]:
        clauses: List[str] = []
        params: List[Any] = []

        if bookmarked_only:
            clauses.append("bookmarked = 1")
        if date_from:
            clauses.append("created_at >= ?")
            params.append(date_from)
        if date_to:
            clauses.append("created_at <= ?")
            params.append(date_to if "T" in date_to else f"{date_to}T23:59:59.999999+00:00")
        if search:
            like_q = f"%{search.strip()}%"
            clauses.append(
                "(title LIKE ? OR personal_notes LIKE ? OR organisms_json LIKE ? OR ai_summary LIKE ?)"
            )
            params.extend([like_q, like_q, like_q, like_q])
        if species:
            like_sp = f"%{species.strip()}%"
            clauses.append("organisms_json LIKE ?")
            params.append(like_sp)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"SELECT * FROM journal_entries {where_sql} ORDER BY created_at DESC"
        with get_connection(self.db_path) as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
        return [self._decode_journal_row(row) for row in rows]

    def get_journal_entry(self, entry_id: str) -> Optional[Dict[str, Any]]:
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT * FROM journal_entries WHERE id = ?", (entry_id,)
            ).fetchone()
        return self._decode_journal_row(row) if row else None

    def update_journal_entry(
        self, entry_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        existing = self.get_journal_entry(entry_id)
        if not existing:
            return None

        allowed_scalar = {
            "title",
            "personal_notes",
            "observation_location",
            "observation_depth_m",
            "water_temp_c",
            "ai_summary",
        }
        set_clauses: List[str] = ["updated_at = ?"]
        params: List[Any] = [utc_now_iso()]

        for key in allowed_scalar:
            if key in updates:
                set_clauses.append(f"{key} = ?")
                params.append(updates[key])

        if "bookmarked" in updates and updates["bookmarked"] is not None:
            set_clauses.append("bookmarked = ?")
            params.append(1 if updates["bookmarked"] else 0)

        if "scientific_references" in updates and updates["scientific_references"] is not None:
            set_clauses.append("scientific_references_json = ?")
            params.append(json.dumps(updates["scientific_references"]))

        params.append(entry_id)
        sql = f"UPDATE journal_entries SET {', '.join(set_clauses)} WHERE id = ?"
        with get_connection(self.db_path) as conn:
            conn.execute(sql, tuple(params))
        return self.get_journal_entry(entry_id)

    def delete_journal_entry(self, entry_id: str) -> bool:
        with get_connection(self.db_path) as conn:
            cur = conn.execute("DELETE FROM journal_entries WHERE id = ?", (entry_id,))
        return cur.rowcount > 0

    # ------------------------------------------------------------------
    # Scientific API Cache
    # ------------------------------------------------------------------
    def get_cached_api(self, cache_key: str) -> Optional[Dict[str, Any]]:
        now = utc_now_iso()
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT source, source_url, payload_json, retrieved_at, expires_at
                FROM api_cache
                WHERE cache_key = ? AND expires_at > ?
                """,
                (cache_key, now),
            ).fetchone()
        if not row:
            return None
        return {
            "source": row["source"],
            "source_url": row["source_url"],
            "payload": json.loads(row["payload_json"]),
            "retrieved_at": row["retrieved_at"],
            "cached": True,
        }

    def set_cached_api(
        self,
        *,
        cache_key: str,
        source: str,
        source_url: Optional[str],
        payload: Any,
        ttl_seconds: int,
    ) -> str:
        now_dt = datetime.now(timezone.utc)
        retrieved_at = now_dt.isoformat()
        expires_at = (now_dt + timedelta(seconds=ttl_seconds)).isoformat()
        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO api_cache (
                    cache_key, source, source_url, payload_json, retrieved_at, expires_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    cache_key,
                    source,
                    source_url,
                    json.dumps(payload),
                    retrieved_at,
                    expires_at,
                ),
            )
        return retrieved_at
