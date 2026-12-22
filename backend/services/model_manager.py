"""Lazy YOLO model loading, CPU/optional-CUDA management, and class inspection."""

from __future__ import annotations

import gc
import logging
import os
import shutil
import threading
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

import torch

from backend.config import Settings
from backend.schemas.common import ModelInfo

logger = logging.getLogger(__name__)

MARINE_WORLD_CLASSES = (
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
)

YOLO_WORLD_WEIGHT_URL = (
    "https://github.com/ultralytics/assets/releases/download/v8.4.0/"
    "yolov8s-worldv2.pt"
)
WORLD_WEIGHT_DOWNLOAD_LOCK = threading.Lock()


@dataclass(frozen=True)
class ModelSpec:
    """Static descriptor for a registered marine detection model."""

    id: str
    name: str
    role: str
    architecture: str
    path: Path
    is_default: bool
    source: str
    source_url: Optional[str]
    limitations: str
    downloadable: bool = False
    use_yolo_world: bool = False


class ModelManager:
    """Loads YOLO models lazily on demand and avoids holding multiple models in RAM."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        os.environ.setdefault("YOLO_CONFIG_DIR", str(settings.ultralytics_dir))
        self._lock = threading.Lock()
        self._active_model_id: Optional[str] = None
        self._active_model = None
        self._active_model_path: Optional[Path] = None
        self._cached_labels: Dict[str, List[str]] = {}

        self._specs: Dict[str, ModelSpec] = {
            "automatic_marine_discovery": ModelSpec(
                id="automatic_marine_discovery",
                name="Automatic Marine Discovery (YOLO-World)",
                role="Default open-vocabulary detector for general underwater photographs",
                architecture="YOLOv8s-World v2 (Ultralytics)",
                path=settings.yolo_world_model_path,
                is_default=True,
                source="Ultralytics YOLO-World v2 pretrained weights",
                source_url=YOLO_WORLD_WEIGHT_URL,
                limitations=(
                    "Uses a fixed marine vocabulary. Automatic cross-model routing is disabled "
                    "until representative validation supports it. General labels are not exact species identifications."
                ),
                downloadable=True,
                use_yolo_world=True,
            ),
            "general_marine_animals": ModelSpec(
                id="general_marine_animals",
                name="General Marine Animals (YOLO-World)",
                role="Open-vocabulary detection using the configured marine categories",
                architecture="YOLOv8s-World v2 (Ultralytics)",
                path=settings.yolo_world_model_path,
                is_default=False,
                source="Ultralytics YOLO-World v2 pretrained weights",
                source_url=YOLO_WORLD_WEIGHT_URL,
                limitations=(
                    "Shares the general marine vocabulary with Automatic Marine Discovery. "
                    "Automatic cross-model routing is intentionally not enabled."
                ),
                downloadable=True,
                use_yolo_world=True,
            ),
            "mbari_315k_yolov8": ModelSpec(
                id="mbari_315k_yolov8",
                name="Deep-Sea Exploration (MBARI 315k YOLOv8)",
                role="Deep-sea and ROV-focused marine detector",
                architecture="YOLOv8 (Ultralytics)",
                path=settings.mbari_model_path,
                is_default=False,
                source="MBARI / FathomNet Pretrained Model",
                source_url="https://huggingface.co/FathomNet/MBARI-315k-yolov8",
                limitations=(
                    "Trained primarily on MBARI Monterey Bay / Eastern Pacific ROV imagery across 499 labels "
                    "(species, genera, families, higher taxa, detritus, and ROV equipment). "
                    "Not every label corresponds to an exact species; non-Pacific habitats or shallow reef taxa may be underrepresented."
                ),
            ),
            "marine_detection_v1": ModelSpec(
                id="marine_detection_v1",
                name="Custom Research Model (YOLO11n v1)",
                role="Experimental custom-trained pilot detector",
                architecture="YOLO11n (Ultralytics)",
                path=settings.custom_model_path,
                is_default=False,
                source="OceanSearch.ai Pilot Model trained on FathomNet imagery",
                source_url="https://fathomnet.org/",
                limitations=(
                    "Experimental pilot model trained only on two FathomNet deep-sea concepts: "
                    "Deepsea Sole (Embassichthys bathybius) and Sea Urchin (Strongylocentrotus fragilis). "
                    "No formal benchmark accuracy is claimed without an independent held-out evaluation."
                ),
            ),
        }

    def resolve_device(self) -> str:
        """Use CPU by default; allow CUDA only if explicitly requested and available."""
        requested = self.settings.yolo_device.strip().lower()
        if requested.startswith("cuda") and torch.cuda.is_available():
            return requested
        return "cpu"

    def get_model_spec(self, model_id: Optional[str] = None) -> ModelSpec:
        """Return spec for requested model_id or the general marine default."""
        target_id = model_id or "automatic_marine_discovery"
        if target_id not in self._specs:
            raise ValueError(f"Unknown model identifier '{target_id}'.")
        return self._specs[target_id]

    def list_models(self) -> List[ModelInfo]:
        """Return metadata for all configured models without forcing unnecessary heavy loads."""
        device = self.resolve_device()
        result: List[ModelInfo] = []
        for spec in self._specs.values():
            exists = spec.path.is_file()
            loaded = self._active_model_id == spec.id and self._active_model is not None
            labels = self._cached_labels.get(spec.id, [])
            num_classes = len(labels) if labels else None
            if loaded and self._active_model is not None:
                names = self._model_labels(self._active_model)
                self._cached_labels[spec.id] = names
                labels = names
                num_classes = len(names)
            result.append(
                ModelInfo(
                    id=spec.id,
                    name=spec.name,
                    role=spec.role,
                    architecture=spec.architecture,
                    file_name=spec.path.name,
                    exists=exists,
                    downloadable=spec.downloadable,
                    is_default=spec.is_default,
                    loaded=loaded,
                    device=device,
                    num_classes=num_classes,
                    sample_labels=labels[:24],
                    source=spec.source,
                    source_url=spec.source_url,
                    limitations=spec.limitations,
                )
            )
        return result

    @property
    def active_model_id(self) -> Optional[str]:
        return self._active_model_id

    @property
    def lock(self) -> threading.Lock:
        return self._lock

    def get_loaded_model(self, model_id: Optional[str] = None):
        """Lazily load and return the requested YOLO model, unloading any other model first."""
        spec = self.get_model_spec(model_id)
        self._ensure_weight(spec)

        if self._active_model_id == spec.id and self._active_model is not None:
            return self._active_model, spec
        if self._active_model is not None and self._active_model_path == spec.path:
            self._active_model_id = spec.id
            return self._active_model, spec

        if self._active_model is not None and self._active_model_id != spec.id:
            self._active_model = None
            self._active_model_id = None
            self._active_model_path = None
            gc.collect()

        model = self._create_model(spec)
        labels = self._model_labels(model)
        self._cached_labels[spec.id] = labels
        self._active_model = model
        self._active_model_id = spec.id
        self._active_model_path = spec.path
        return model, spec

    def create_tracking_model(self, model_id: Optional[str] = None):
        """Create a dedicated model instance so each video job owns its tracker state."""
        spec = self.get_model_spec(model_id)
        self._ensure_weight(spec)
        return self._create_model(spec), spec

    @staticmethod
    def _create_model(spec: ModelSpec):
        """Construct an Ultralytics model and configure its fixed marine vocabulary."""
        if spec.use_yolo_world:
            from ultralytics import YOLOWorld

            model = YOLOWorld(str(spec.path))
            model.set_classes(list(MARINE_WORLD_CLASSES))
            return model

        from ultralytics import YOLO

        return YOLO(str(spec.path))

    @staticmethod
    def _model_labels(model) -> List[str]:
        """Normalize Ultralytics class names from dict or list representations."""
        names = model.names
        if isinstance(names, dict):
            return [str(names[i]) for i in sorted(names)]
        return [str(name) for name in names]

    @staticmethod
    def _ensure_weight(spec: ModelSpec) -> None:
        """Download the official open-vocabulary weight only when first selected."""
        with WORLD_WEIGHT_DOWNLOAD_LOCK:
            if spec.path.is_file():
                return
            if not spec.downloadable:
                raise FileNotFoundError(
                    f"Required model weight file is missing: {spec.path}"
                )

            spec.path.parent.mkdir(parents=True, exist_ok=True)
            temporary_path = spec.path.with_name(f"{spec.path.name}.download")
            logger.info("Downloading YOLO-World weights from %s", spec.source_url)
            try:
                request = urllib.request.Request(
                    spec.source_url or YOLO_WORLD_WEIGHT_URL,
                    headers={"User-Agent": "OceanSearch.ai local model setup"},
                )
                with urllib.request.urlopen(request, timeout=60) as response:
                    with temporary_path.open("wb") as downloaded:
                        shutil.copyfileobj(response, downloaded)
                if temporary_path.stat().st_size == 0:
                    raise RuntimeError("The YOLO-World weight download was empty.")
                temporary_path.replace(spec.path)
            except Exception as exc:
                temporary_path.unlink(missing_ok=True)
                raise RuntimeError(
                    f"Could not download YOLO-World weights to {spec.path}: {exc}"
                ) from exc

    def get_all_labels(self, model_id: Optional[str] = None) -> List[str]:
        """Return dynamic class labels read from the selected model."""
        spec = self.get_model_spec(model_id)
        if spec.use_yolo_world:
            return list(MARINE_WORLD_CLASSES)
        if spec.id in self._cached_labels:
            return list(self._cached_labels[spec.id])
        with self._lock:
            model, _ = self.get_loaded_model(spec.id)
            return self._model_labels(model)

    def reset_tracker_state(self, model) -> None:
        """Clear Ultralytics predictor/tracker state cleanly between video jobs."""
        if getattr(model, "predictor", None) is not None:
            model.predictor = None
