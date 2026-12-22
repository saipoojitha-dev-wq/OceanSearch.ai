"""Real YOLO CPU/optional-CUDA underwater photograph analysis service."""

from __future__ import annotations

import time
import uuid
from collections import defaultdict
from dataclasses import replace
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

import cv2
import numpy as np

from backend.config import Settings
from backend.database.repository import OceanRepository, utc_now_iso
from backend.schemas.analysis import (
    DetectedOrganism,
    GroupedLabelCount,
    ImageAnalysisResponse,
)
from backend.schemas.common import BoundingBox
from backend.services.file_manager import FileManager
from backend.services.bioclip_classifier import BioClipClassifier
from backend.services.image_enhancer import enhance_underwater_image
from backend.services.model_manager import ModelManager
from backend.services.taxonomy_mapper import interpret_label


def find_conflicting_prediction_indices(
    predictions: List[Tuple[str, Tuple[float, float, float, float]]],
    overlap_threshold: float = 0.7,
) -> Dict[int, Set[str]]:
    """Flag strongly overlapping boxes with different labels without ranking their scores."""
    conflicts: Dict[int, Set[str]] = defaultdict(set)
    for left_index, (left_label, left_box) in enumerate(predictions):
        lx1, ly1, lx2, ly2 = left_box
        left_area = max(0.0, lx2 - lx1) * max(0.0, ly2 - ly1)
        for right_index in range(left_index + 1, len(predictions)):
            right_label, right_box = predictions[right_index]
            if left_label == right_label:
                continue
            rx1, ry1, rx2, ry2 = right_box
            intersection_width = max(0.0, min(lx2, rx2) - max(lx1, rx1))
            intersection_height = max(0.0, min(ly2, ry2) - max(ly1, ry1))
            intersection = intersection_width * intersection_height
            right_area = max(0.0, rx2 - rx1) * max(0.0, ry2 - ry1)
            union = left_area + right_area - intersection
            overlap = intersection / union if union > 0 else 0.0
            if overlap >= overlap_threshold:
                conflicts[left_index].add(right_label)
                conflicts[right_index].add(left_label)
    return conflicts


def draw_detections_on_frame(
    frame_bgr: np.ndarray,
    detections: List[DetectedOrganism],
) -> np.ndarray:
    """Draw clean scientific bounding boxes and readable labels on an image copy."""
    canvas = frame_bgr.copy()
    h, w = canvas.shape[:2]
    scale = max(0.45, min(w, h) / 950.0)
    thickness = max(2, int(round(min(w, h) / 360.0)))

    for det in detections:
        x1 = max(0, int(round(det.bbox.x1)))
        y1 = max(0, int(round(det.bbox.y1)))
        x2 = min(w - 1, int(round(det.bbox.x2)))
        y2 = min(h - 1, int(round(det.bbox.y2)))

        if not det.is_biological:
            color = (140, 160, 175)  # Muted slate for gear/substrate/detritus
        elif det.uncertain:
            color = (60, 190, 245)   # Warm amber (BGR) for low-confidence detections
        else:
            color = (232, 216, 100)  # Bioluminescent cyan (BGR: #64D8E8)

        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, thickness, lineType=cv2.LINE_AA)

        display_name = det.common_name or det.scientific_name or det.raw_label
        if det.track_id is not None:
            caption = f"#{det.track_id} {display_name} {det.confidence:.0%}"
        else:
            caption = f"{display_name} {det.confidence:.0%}"
        if det.uncertain:
            caption += " (?)"

        (tw, th), baseline = cv2.getTextSize(
            caption, cv2.FONT_HERSHEY_SIMPLEX, scale, max(1, thickness - 1)
        )
        pad_x, pad_y = 6, 4
        box_top = max(0, y1 - th - baseline - pad_y * 2)
        box_bottom = min(h - 1, box_top + th + baseline + pad_y * 2)
        box_right = min(w - 1, x1 + tw + pad_x * 2)

        cv2.rectangle(canvas, (x1, box_top), (box_right, box_bottom), (19, 11, 2), -1)
        cv2.rectangle(canvas, (x1, box_top), (box_right, box_bottom), color, 1)
        cv2.putText(
            canvas,
            caption,
            (x1 + pad_x, box_bottom - baseline - pad_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            scale,
            (245, 244, 234),
            max(1, thickness - 1),
            cv2.LINE_AA,
        )

    return canvas


class ImageAnalyzerService:
    """Executes real YOLO inference on uploaded underwater photographs."""

    def __init__(
        self,
        settings: Settings,
        repository: OceanRepository,
        file_manager: FileManager,
        model_manager: ModelManager,
        bioclip_classifier: BioClipClassifier,
    ) -> None:
        self.settings = settings
        self.repo = repository
        self.files = file_manager
        self.models = model_manager
        self.bioclip = bioclip_classifier

    def analyze(
        self,
        *,
        original_path: Path,
        original_rel_path: str,
        width: int,
        height: int,
        model_id: str,
        confidence_threshold: float,
        enhance: bool = False,
        color_correction: bool = True,
        run_on_enhanced: bool = False,
        classify_species: bool = False,
    ) -> ImageAnalysisResponse:
        analysis_id = uuid.uuid4().hex
        enhanced_rel_path: Optional[str] = None
        enhanced_url: Optional[str] = None
        enhancement_disclaimer: Optional[str] = None

        inference_target_path = original_path
        if enhance:
            enhanced_dest = self.settings.annotated_dir / f"{analysis_id}_enhanced.png"
            _, enhancement_disclaimer = enhance_underwater_image(
                original_path,
                enhanced_dest,
                apply_color_correction=color_correction,
            )
            enhanced_rel_path = self.files.to_relative_path(enhanced_dest)
            enhanced_url = self.files.to_public_url(enhanced_rel_path)
            if run_on_enhanced:
                inference_target_path = enhanced_dest

        device = self.models.resolve_device()
        start_time = time.perf_counter()
        with self.models.lock:
            model, spec = self.models.get_loaded_model(model_id)
            results = model.predict(
                source=str(inference_target_path),
                conf=confidence_threshold,
                imgsz=self.settings.inference_imgsz,
                device=device,
                verbose=False,
            )
        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)

        detections: List[DetectedOrganism] = []
        grouped: Dict[str, List[DetectedOrganism]] = defaultdict(list)
        conflicting_labels: Dict[int, Set[str]] = {}
        base_img = cv2.imread(str(inference_target_path), cv2.IMREAD_COLOR)
        if base_img is None:
            raise ValueError("Unable to decode saved photograph for annotation.")

        if results:
            res = results[0]
            predictions = [
                (
                    str(model.names[int(box.cls.item())]),
                    tuple(float(value) for value in box.xyxy[0].tolist()),
                )
                for box in res.boxes
            ]
            conflicting_labels = find_conflicting_prediction_indices(predictions)
            for idx, box in enumerate(res.boxes):
                cls_idx = int(box.cls.item())
                raw_label = str(model.names[cls_idx])
                conf = round(float(box.conf.item()), 4)
                x1, y1, x2, y2 = [round(float(v), 2) for v in box.xyxy[0].tolist()]

                taxon = interpret_label(raw_label, spec.id)
                low_detector_confidence = conf < self.settings.uncertain_confidence_threshold
                conflict_labels = conflicting_labels.get(idx, set())
                uncertain = low_detector_confidence or bool(conflict_labels)
                bioclip_predicted = False

                notes: List[str] = []
                if taxon.provenance_note:
                    notes.append(taxon.provenance_note)
                if (
                    classify_species
                    and not uncertain
                    and taxon.is_biological
                    and taxon.taxonomic_rank == "broad_group"
                ):
                    crop = base_img[
                        max(0, int(y1)):min(base_img.shape[0], int(y2)),
                        max(0, int(x1)):min(base_img.shape[1], int(x2)),
                    ]
                    prediction = self.bioclip.classify_crop(crop, raw_label)
                    if prediction:
                        taxon = replace(
                            taxon,
                            scientific_name=prediction.scientific_name,
                            taxonomic_rank="species",
                            taxon_query=prediction.scientific_name,
                        )
                        bioclip_predicted = True
                        uncertain = True
                        notes.append(
                            "Optional BioCLIP crop classification proposed this candidate from a "
                            "limited category-specific list; independently verify before citing."
                        )
                    else:
                        uncertain = True
                        notes.append(
                            "BioCLIP could not distinguish a species confidently from its candidate list; "
                            "the broader model category is retained."
                        )
                if low_detector_confidence:
                    notes.append(
                        f"Confidence ({conf:.0%}) is below {self.settings.uncertain_confidence_threshold:.0%}; "
                        "identification is uncertain and requires visual verification."
                    )
                if conflict_labels:
                    alternatives = ", ".join(sorted({raw_label, *conflict_labels}))
                    notes.append(
                        "Overlapping detections from the same model proposed conflicting categories "
                        f"({alternatives}); neither label was selected and the observation is uncertain."
                    )
                elif taxon.taxonomic_rank == "species" and not bioclip_predicted:
                    notes.append("Model predicted species-level taxon; verify morphology before citing.")
                elif taxon.is_biological and not bioclip_predicted:
                    notes.append(
                        f"Identified at {taxon.taxonomic_rank.replace('_', ' ')} level; exact species is not asserted."
                    )

                det = DetectedOrganism(
                    detection_id=f"{analysis_id}_{idx + 1}",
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
                )
                detections.append(det)
                grouped[det.scientific_name or raw_label].append(det)

        # Render annotated output onto the visual target (original by default)
        annotated_img = draw_detections_on_frame(base_img, detections)
        annotated_dest = self.settings.annotated_dir / f"{analysis_id}_annotated.png"
        cv2.imwrite(str(annotated_dest), annotated_img)
        annotated_rel_path = self.files.to_relative_path(annotated_dest)

        grouped_counts: List[GroupedLabelCount] = []
        for _, items in sorted(
            grouped.items(), key=lambda kv: (-len(kv[1]), -max(x.confidence for x in kv[1]))
        ):
            rep = items[0]
            confs = [x.confidence for x in items]
            grouped_counts.append(
                GroupedLabelCount(
                    raw_label=rep.raw_label,
                    common_name=rep.common_name,
                    scientific_name=rep.scientific_name,
                    taxonomic_rank=rep.taxonomic_rank,
                    category=rep.category,
                    is_biological=rep.is_biological,
                    count=len(items),
                    max_confidence=round(max(confs), 4),
                    avg_confidence=round(sum(confs) / len(confs), 4),
                    uncertain_detections=sum(1 for x in items if x.uncertain),
                    taxon_query=rep.taxon_query,
                )
            )

        bio_count = sum(1 for d in detections if d.is_biological)
        uncertain_count = sum(1 for d in detections if d.uncertain)

        if not detections:
            status_message = (
                f"No supported marine organisms were confidently detected above {confidence_threshold:.0%}. "
                "This does not mean the image contains no marine life — organisms may fall outside "
                "the model's trained classes or be obscured by underwater visibility."
            )
        elif bio_count == 0:
            status_message = (
                f"Detected {len(detections)} non-organism feature(s) (e.g., gear, substrate, or detritus), "
                "but no supported marine animals were confidently detected."
            )
        elif conflicting_labels:
            status_message = (
                f"Detected {bio_count} marine label box(es) using {spec.name}; overlapping category "
                "predictions conflict, so these labels and the organism count require visual verification."
            )
        else:
            status_message = (
                f"Detected {bio_count} marine organism(s) across {len(grouped_counts)} recognized label(s) "
                f"using {spec.name}."
            )

        now_iso = utc_now_iso()
        response = ImageAnalysisResponse(
            analysis_id=analysis_id,
            model_id=spec.id,
            model_name=spec.name,
            device_used=device,
            confidence_threshold=confidence_threshold,
            uncertain_threshold=self.settings.uncertain_confidence_threshold,
            imgsz=self.settings.inference_imgsz,
            processing_time_ms=elapsed_ms,
            image_width=width,
            image_height=height,
            original_url=self.files.to_public_url(original_rel_path) or "",
            annotated_url=self.files.to_public_url(annotated_rel_path) or "",
            enhanced_url=enhanced_url,
            enhancement_applied=enhance,
            enhancement_disclaimer=enhancement_disclaimer,
            species_classification_enabled=classify_species,
            detection_count=len(detections),
            biological_detection_count=bio_count,
            uncertain_count=uncertain_count,
            status_message=status_message,
            grouped_counts=grouped_counts,
            detections=detections,
            created_at=now_iso,
        )

        self.repo.save_analysis(
            analysis_id=analysis_id,
            kind="image",
            model_id=spec.id,
            model_name=spec.name,
            confidence_threshold=confidence_threshold,
            original_rel_path=original_rel_path,
            annotated_rel_path=annotated_rel_path,
            enhanced_rel_path=enhanced_rel_path,
            enhancement_applied=enhance,
            duration_sec=None,
            processing_time_ms=elapsed_ms,
            result_payload=response.model_dump(),
        )
        return response
