"""Tests for BioCLIP candidate abstention and marine species vocabulary."""

from __future__ import annotations

import pytest

from backend.services.bioclip_classifier import (
    MARINE_SPECIES_CANDIDATES,
    select_species_candidate,
)


def test_bioclip_abstains_when_candidate_scores_are_close():
    candidates = ("Chelonia mydas", "Caretta caretta", "Dermochelys coriacea")

    prediction = select_species_candidate(candidates, (0.34, 0.32, 0.18))

    assert prediction is None


def test_bioclip_returns_only_a_whitelisted_candidate_after_clear_margin():
    candidates = MARINE_SPECIES_CANDIDATES["sea turtle"]

    prediction = select_species_candidate(
        candidates,
        (0.38, 0.24, 0.19, 0.15, 0.12),
    )

    assert prediction is not None
    assert prediction.scientific_name == "Chelonia mydas"
    assert prediction.similarity_margin == pytest.approx(0.14)


def test_bioclip_rejects_weak_candidate_and_invalid_score_shapes():
    candidates = ("Chelonia mydas", "Caretta caretta")

    assert select_species_candidate(candidates, (0.21, 0.16)) is None
    with pytest.raises(ValueError):
        select_species_candidate(candidates, (0.4,))
