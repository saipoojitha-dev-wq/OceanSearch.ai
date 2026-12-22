"""SQLite database initialization and connection helpers."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS analyses (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL CHECK(kind IN ('image', 'video')),
    model_id TEXT NOT NULL,
    model_name TEXT NOT NULL,
    confidence_threshold REAL NOT NULL,
    original_rel_path TEXT NOT NULL,
    annotated_rel_path TEXT,
    enhanced_rel_path TEXT,
    enhancement_applied INTEGER NOT NULL DEFAULT 0,
    duration_sec REAL,
    processing_time_ms REAL,
    result_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_analyses_kind_created ON analyses(kind, created_at DESC);

CREATE TABLE IF NOT EXISTS video_jobs (
    job_id TEXT PRIMARY KEY,
    analysis_id TEXT,
    status TEXT NOT NULL CHECK(status IN ('queued', 'processing', 'completed', 'cancelled', 'failed')),
    progress REAL NOT NULL DEFAULT 0.0,
    frames_processed INTEGER NOT NULL DEFAULT 0,
    total_frames_to_process INTEGER NOT NULL DEFAULT 0,
    current_stage TEXT NOT NULL DEFAULT 'queued',
    error_message TEXT,
    video_rel_path TEXT NOT NULL,
    result_json TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_video_jobs_status ON video_jobs(status, updated_at DESC);

CREATE TABLE IF NOT EXISTS journal_entries (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    analysis_id TEXT,
    entry_type TEXT NOT NULL CHECK(entry_type IN ('photo', 'video', 'field_note')),
    original_media_path TEXT,
    annotated_media_path TEXT,
    snapshots_json TEXT NOT NULL DEFAULT '[]',
    organisms_json TEXT NOT NULL DEFAULT '[]',
    counts_summary_json TEXT NOT NULL DEFAULT '{}',
    video_timestamps_json TEXT NOT NULL DEFAULT '[]',
    ai_summary TEXT,
    personal_notes TEXT NOT NULL DEFAULT '',
    scientific_references_json TEXT NOT NULL DEFAULT '[]',
    observation_location TEXT,
    observation_depth_m REAL,
    water_temp_c REAL,
    bookmarked INTEGER NOT NULL DEFAULT 0,
    model_used TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_journal_created ON journal_entries(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_journal_bookmarked ON journal_entries(bookmarked, created_at DESC);

CREATE TABLE IF NOT EXISTS api_cache (
    cache_key TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    source_url TEXT,
    payload_json TEXT NOT NULL,
    retrieved_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_api_cache_expires ON api_cache(expires_at);
"""


def init_database(db_path: Path) -> None:
    """Create tables and indexes in the local SQLite database."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(db_path), timeout=30.0) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.commit()


@contextmanager
def get_connection(db_path: Path) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection configured with Row factory."""
    conn = sqlite3.connect(str(db_path), timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
