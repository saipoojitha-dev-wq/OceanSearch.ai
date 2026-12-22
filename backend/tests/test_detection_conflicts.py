"""Tests that overlapping disagreement is exposed instead of selecting a class."""

from __future__ import annotations

from backend.services.image_analyzer import find_conflicting_prediction_indices


def test_overlapping_different_categories_are_both_flagged():
    predictions = [
        ("Whale", (10.0, 10.0, 100.0, 100.0)),
        ("Sea turtle", (12.0, 12.0, 98.0, 98.0)),
    ]

    conflicts = find_conflicting_prediction_indices(predictions)

    assert conflicts == {0: {"Sea turtle"}, 1: {"Whale"}}


def test_same_category_or_separate_animals_are_not_conflicts():
    predictions = [
        ("Fish", (0.0, 0.0, 40.0, 40.0)),
        ("Fish", (1.0, 1.0, 39.0, 39.0)),
        ("Shark", (60.0, 60.0, 100.0, 100.0)),
    ]

    assert find_conflicting_prediction_indices(predictions) == {}
