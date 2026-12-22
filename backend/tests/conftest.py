"""Shared pytest fixtures creating isolated storage and SQLite DB per test session."""

from __future__ import annotations

from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from backend.config import get_settings
from backend.main import create_app
from backend.services.container import get_container


@pytest.fixture()
def isolated_client(tmp_path: Path, monkeypatch):
    """Provide a TestClient backed by an isolated temporary storage directory and SQLite DB."""
    storage_dir = tmp_path / "storage"
    db_path = storage_dir / "test_oceansearch.db"
    monkeypatch.setenv("STORAGE_DIR", str(storage_dir))
    monkeypatch.setenv("DATABASE_PATH", str(db_path))
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("IUCN_API_TOKEN", "")

    get_settings.cache_clear()
    get_container.cache_clear()

    app = create_app()
    with TestClient(app) as client:
        yield client, storage_dir, db_path

    get_container.cache_clear()
    get_settings.cache_clear()
