"""Optional, conservative BioCLIP species refinement for marine image crops."""

from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

import cv2
import numpy as np
import torch
from PIL import Image

BIOCLIP_MODEL_ID = "hf-hub:imageomics/bioclip"
MINIMUM_COSINE_SIMILARITY = 0.30
MINIMUM_SIMILARITY_MARGIN = 0.05

MARINE_SPECIES_CANDIDATES: Dict[str, Tuple[str, ...]] = {
    "sea turtle": (
        "Chelonia mydas",
        "Caretta caretta",
        "Dermochelys coriacea",
        "Eretmochelys imbricata",
        "Lepidochelys olivacea",
    ),
    "shark": (
        "Carcharodon carcharias",
        "Rhincodon typus",
        "Galeocerdo cuvier",
        "Sphyrna mokarran",
    ),
    "dolphin": (
        "Tursiops truncatus",
        "Delphinus delphis",
        "Lagenorhynchus obliquidens",
        "Orcinus orca",
    ),
    "whale": (
        "Megaptera novaeangliae",
        "Balaenoptera musculus",
        "Physeter macrocephalus",
        "Eschrichtius robustus",
    ),
    "fish": (
        "Amphiprion ocellaris",
        "Paracanthurus hepatus",
        "Chaetodon auriga",
        "Thunnus albacares",
    ),
    "seahorse": (
        "Hippocampus kuda",
        "Hippocampus comes",
        "Hippocampus abdominalis",
        "Hippocampus zosterae",
    ),
    "octopus": (
        "Enteroctopus dofleini",
        "Octopus vulgaris",
        "Octopus rubescens",
        "Hapalochlaena lunulata",
    ),
    "squid": (
        "Dosidicus gigas",
        "Architeuthis dux",
        "Doryteuthis opalescens",
        "Sepioteuthis lessoniana",
    ),
    "jellyfish": (
        "Aurelia aurita",
        "Chrysaora fuscescens",
        "Poralia rufescens",
        "Turritopsis dohrnii",
    ),
    "stingray": (
        "Mobula birostris",
        "Hypanus americanus",
        "Dasyatis pastinaca",
        "Taeniura lymma",
    ),
    "crab": (
        "Cancer pagurus",
        "Callinectes sapidus",
        "Paralithodes camtschaticus",
        "Chionoecetes tanneri",
    ),
    "lobster": (
        "Homarus americanus",
        "Panulirus interruptus",
        "Palinurus elephas",
    ),
    "shrimp": (
        "Penaeus monodon",
        "Litopenaeus vannamei",
        "Pandalus borealis",
    ),
    "starfish": (
        "Asterias rubens",
        "Pisaster ochraceus",
        "Astropecten aranciacus",
        "Acanthaster planci",
    ),
    "sea urchin": (
        "Strongylocentrotus fragilis",
        "Strongylocentrotus purpuratus",
        "Diadema setosum",
    ),
    "eel": (
        "Anguilla anguilla",
        "Gymnothorax javanicus",
        "Conger conger",
        "Muraena helena",
    ),
    "coral": (
        "Acropora cervicornis",
        "Pocillopora damicornis",
        "Orbicella faveolata",
        "Porites lobata",
    ),
}


@dataclass(frozen=True)
class BioClipPrediction:
    """A species candidate that passed conservative within-model abstention checks."""

    scientific_name: str
    cosine_similarity: float
    similarity_margin: float


def select_species_candidate(
    candidates: Tuple[str, ...],
    similarities: Tuple[float, ...],
) -> Optional[BioClipPrediction]:
    """Return a species only when the best candidate clears absolute and margin checks."""
    if len(candidates) != len(similarities) or len(similarities) < 2:
        raise ValueError("BioCLIP candidate names and scores must have matching lengths.")

    ranked = sorted(
        zip(candidates, similarities),
        key=lambda item: item[1],
        reverse=True,
    )
    best_name, best_score = ranked[0]
    margin = best_score - ranked[1][1]
    if (
        best_score < MINIMUM_COSINE_SIMILARITY
        or margin < MINIMUM_SIMILARITY_MARGIN
    ):
        return None
    return BioClipPrediction(
        scientific_name=best_name,
        cosine_similarity=best_score,
        similarity_margin=margin,
    )


class BioClipClassifier:
    """Loads BioCLIP only when explicitly requested and reuses it across crop calls."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._model = None
        self._preprocess = None
        self._tokenizer = None

    def classify_crop(
        self,
        crop_bgr: np.ndarray,
        marine_label: str,
    ) -> Optional[BioClipPrediction]:
        candidates = MARINE_SPECIES_CANDIDATES.get(marine_label.strip().lower())
        if not candidates or crop_bgr.size == 0:
            return None

        model, preprocess, tokenizer = self._get_model()
        crop_rgb = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(crop_rgb)
        image_tensor = preprocess(image).unsqueeze(0)
        text_tensor = tokenizer([f"a photo of {name}" for name in candidates])

        with torch.inference_mode():
            image_features = model.encode_image(image_tensor)
            text_features = model.encode_text(text_tensor)
            image_features = image_features / image_features.norm(dim=-1, keepdim=True)
            text_features = text_features / text_features.norm(dim=-1, keepdim=True)
            similarities = (image_features @ text_features.T).squeeze(0).tolist()

        return select_species_candidate(
            candidates,
            tuple(float(score) for score in similarities),
        )

    def _get_model(self):
        if self._model is not None:
            return self._model, self._preprocess, self._tokenizer

        with self._lock:
            if self._model is None:
                try:
                    import open_clip
                except ImportError as exc:
                    raise RuntimeError(
                        "Optional BioCLIP support requires open_clip_torch. "
                        "Run setup.ps1 to install backend requirements."
                    ) from exc

                model, _, preprocess = open_clip.create_model_and_transforms(
                    BIOCLIP_MODEL_ID,
                    device="cpu",
                )
                model.eval()
                self._model = model
                self._preprocess = preprocess
                self._tokenizer = open_clip.get_tokenizer(BIOCLIP_MODEL_ID)

        return self._model, self._preprocess, self._tokenizer
