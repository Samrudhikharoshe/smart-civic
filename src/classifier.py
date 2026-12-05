"""Complaint category classification.

Primary model: a scikit-learn ``TfidfVectorizer`` + ``LogisticRegression``
pipeline trained on the labelled dataset in ``data/``.  A compact keyword
heuristic is used as a fallback when no trained model is available yet, so the
application always produces a useful prediction.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib

from . import config
from .nlp import clean_text, normalize

try:  # pragma: no cover - import guard
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import accuracy_score, classification_report
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import Pipeline

    _SKLEARN_AVAILABLE = True
except Exception:  # pragma: no cover
    _SKLEARN_AVAILABLE = False


# --------------------------------------------------------------------------- #
# Fallback heuristic
# --------------------------------------------------------------------------- #
_KEYWORD_RULES: dict[str, tuple[str, ...]] = {
    "Roads & Potholes": ("pothole", "road", "asphalt", "speed breaker", "footpath", "pavement", "crater"),
    "Street Lighting": ("streetlight", "street light", "lamp", "lighting", "bulb", "dark", "pole"),
    "Garbage & Sanitation": ("garbage", "trash", "waste", "dump", "litter", "bin", "sweeping", "filth"),
    "Water Supply": ("water", "tap", "supply", "pipe", "pipeline", "tanker", "drinking"),
    "Drainage & Sewage": ("drain", "sewage", "manhole", "sewer", "overflow", "stagnant", "clogged"),
    "Electricity Supply": ("electricity", "power", "outage", "transformer", "wire", "shock", "voltage", "blackout"),
    "Traffic & Signals": ("traffic", "signal", "congestion", "jam", "zebra", "parking", "junction"),
    "Public Safety": ("safety", "unsafe", "crime", "theft", "assault", "harass", "danger", "accident"),
    "Parks & Trees": ("park", "garden", "tree", "branch", "playground", "lawn"),
    "Stray Animals": ("stray", "dog", "cattle", "cow", "monkey", "animal", "rabies", "pig"),
    "Noise Pollution": ("noise", "loud", "speaker", "horn", "sound", "dj"),
    "Air Pollution": ("smoke", "dust", "pollution", "burning", "smog", "emission", "air"),
    "Encroachment & Construction": ("encroach", "illegal", "construction", "vendor", "hawker", "debris", "demolition"),
}


def heuristic_category(text: str) -> tuple[str, float]:
    """Score categories by keyword overlap; return ``(category, confidence)``."""
    normalized = normalize(text)
    scores: dict[str, int] = {}
    for category, keywords in _KEYWORD_RULES.items():
        hits = sum(1 for keyword in keywords if keyword in normalized)
        if hits:
            scores[category] = hits
    if not scores:
        return "Others", 0.25
    best = max(scores, key=scores.get)
    total = sum(scores.values())
    confidence = round(scores[best] / total, 3)
    return best, min(0.6, max(0.3, confidence))


# --------------------------------------------------------------------------- #
# Trained model
# --------------------------------------------------------------------------- #
_model_cache: dict[str, Any] | None = None


def is_trained(model_path: Path | None = None) -> bool:
    return (model_path or config.MODEL_PATH).exists()


def _build_pipeline() -> "Pipeline":
    return Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    preprocessor=clean_text,
                    ngram_range=(1, 2),
                    min_df=1,
                    max_features=30000,
                    sublinear_tf=True,
                ),
            ),
            ("clf", LogisticRegression(max_iter=2000, C=8.0, n_jobs=None)),
        ]
    )


def train(
    dataset_path: Path | None = None,
    model_path: Path | None = None,
    test_size: float = 0.2,
    random_state: int = 42,
) -> dict[str, Any]:
    """Train and persist the category + priority classifiers."""
    if not _SKLEARN_AVAILABLE:  # pragma: no cover
        raise RuntimeError("scikit-learn is required for training")

    import pandas as pd

    dataset_path = dataset_path or config.DATASET_PATH
    model_path = model_path or config.MODEL_PATH
    frame = pd.read_csv(dataset_path)
    if not {"title", "description", "category"} <= set(frame.columns):
        raise ValueError("Dataset must contain title, description and category columns")

    frame = frame.fillna("")
    text = (frame["title"] + ". " + frame["description"]).tolist()

    # ---- category classifier ------------------------------------------- #
    y_cat = frame["category"].tolist()
    x_train, x_test, y_train, y_test = train_test_split(
        text, y_cat, test_size=test_size, random_state=random_state, stratify=y_cat
    )
    category_model = _build_pipeline()
    category_model.fit(x_train, y_train)
    predictions = category_model.predict(x_test)
    category_accuracy = round(float(accuracy_score(y_test, predictions)), 4)

    # ---- priority classifier (optional column) ------------------------- #
    priority_model = None
    priority_accuracy = None
    if "priority" in frame.columns and frame["priority"].nunique() > 1:
        y_pri = frame["priority"].tolist()
        p_train, p_test, yp_train, yp_test = train_test_split(
            text, y_pri, test_size=test_size, random_state=random_state, stratify=y_pri
        )
        priority_model = _build_pipeline()
        priority_model.fit(p_train, yp_train)
        priority_accuracy = round(float(accuracy_score(yp_test, priority_model.predict(p_test))), 4)

    # refit on the full corpus before saving
    category_model.fit(text, y_cat)
    if priority_model is not None:
        priority_model.fit(text, frame["priority"].tolist())

    artifact = {
        "category_model": category_model,
        "priority_model": priority_model,
        "labels": sorted(set(y_cat)),
        "metrics": {
            "category_accuracy": category_accuracy,
            "priority_accuracy": priority_accuracy,
            "n_samples": len(frame),
        },
        "report": classification_report(y_test, predictions, zero_division=0),
    }
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, model_path)
    _reload_cache(model_path)
    return artifact["metrics"]


def _reload_cache(model_path: Path | None = None) -> None:
    global _model_cache
    path = model_path or config.MODEL_PATH
    _model_cache = joblib.load(path) if path.exists() else None


def get_artifact(model_path: Path | None = None) -> dict[str, Any] | None:
    global _model_cache
    if _model_cache is None:
        _reload_cache(model_path)
    return _model_cache


def predict_category(text: str) -> tuple[str, float, str]:
    """Return ``(category, confidence, source)``."""
    artifact = get_artifact()
    if artifact is not None:
        model = artifact["category_model"]
        probabilities = model.predict_proba([text])[0]
        index = int(probabilities.argmax())
        return str(model.classes_[index]), round(float(probabilities[index]), 3), "ml"
    category, confidence = heuristic_category(text)
    return category, confidence, "heuristic"


def predict_priority(text: str) -> tuple[str | None, float]:
    artifact = get_artifact()
    if artifact is None or artifact.get("priority_model") is None:
        return None, 0.0
    model = artifact["priority_model"]
    probabilities = model.predict_proba([text])[0]
    index = int(probabilities.argmax())
    return str(model.classes_[index]), round(float(probabilities[index]), 3)
