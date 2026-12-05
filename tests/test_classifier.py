"""Classifier and AI-engine tests."""

import pytest

from src import classifier
from src.ai_engine import analyse_complaint


def test_heuristic_fallback_detects_category():
    category, confidence = classifier.heuristic_category(
        "There is a big pothole on the road and vehicles are getting damaged"
    )
    assert category == "Roads & Potholes"
    assert 0 < confidence <= 1


def test_predict_category_returns_tuple():
    category, confidence, source = classifier.predict_category(
        "Garbage is not being collected and the bin is overflowing"
    )
    assert source in {"ml", "heuristic"}
    assert 0 <= confidence <= 1
    assert category


@pytest.mark.skipif(not classifier.is_trained(), reason="model not trained")
def test_trained_model_predicts_reasonable_category():
    category, confidence, source = classifier.predict_category(
        "The street light near my house has not been working for a week"
    )
    assert source == "ml"
    assert confidence > 0.3
    assert category in {"Street Lighting", "Electricity Supply", "Others"}


def test_analyse_complaint_structure(db):
    analysis = analyse_complaint(
        db,
        title="Open manhole",
        description="An open manhole near the school is dangerous for children",
        selected_category="Others",
        latitude=28.61,
        longitude=77.20,
        check_duplicates=False,
    )
    payload = analysis.to_dict()
    assert payload["effective_category"]
    assert payload["sentiment"] in {"Positive", "Neutral", "Negative"}
    assert payload["priority"] in {"Low", "Medium", "High", "Critical"}
    assert 0 <= payload["priority_score"] <= 100
    assert payload["department_id"] is not None


def test_ai_category_used_when_user_defers(db):
    analysis = analyse_complaint(
        db,
        title="Water pipe leaking",
        description="Drinking water pipeline is leaking on the main road continuously",
        selected_category="Others",
        check_duplicates=False,
    )
    assert analysis.effective_category != "Others"
