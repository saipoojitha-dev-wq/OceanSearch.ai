"""FastAPI entrypoint for the OceanSearch.ai backend."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.api import (
    routes_analysis,
    routes_chat,
    routes_distribution,
    routes_health,
    routes_journal,
    routes_models,
    routes_species,
)
from backend.config import get_settings
from backend.services.container import get_container


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize workspace storage, Ultralytics config path, and SQLite database on startup."""
    container = get_container()
    os.environ.setdefault("YOLO_CONFIG_DIR", str(container.settings.ultralytics_dir))
    yield


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application."""
    settings = get_settings()
    settings.ensure_directories()

    app = FastAPI(
        title="OceanSearch.ai API",
        description=(
            "Intelligent Marine Life Exploration and Discovery Platform — "
            "CPU-first YOLO inference, ByteTrack tracking, WoRMS/OBIS scientific atlas, "
            "Field Journal, and Generative AI Marine Assistant."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.mount(
        "/storage",
        StaticFiles(directory=str(settings.storage_dir)),
        name="storage",
    )

    app.include_router(routes_health.router)
    app.include_router(routes_models.router)
    app.include_router(routes_analysis.router)
    app.include_router(routes_species.router)
    app.include_router(routes_distribution.router)
    app.include_router(routes_chat.router)
    app.include_router(routes_journal.router)

    return app


app = create_app()
