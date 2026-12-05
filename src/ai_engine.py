"""AI engine facade.

:func:`analyse_complaint` is the single entry point used by the UI.  It pulls
together classification, sentiment, priority, image analysis and duplicate
detection and returns one structured result object.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from . import classifier, image_analysis
from .database import Database
from .dedupe import find_duplicates
from .nlp import analyze_sentiment, clean_text, extract_keywords
from .priority import compute_priority, sla_hours_for
from .schema import department_id_for_category


@dataclass
class Analysis:
    cleaned_text: str
    predicted_category: str
    category_confidence: float
    category_source: str
    effective_category: str
    sentiment: str
    sentiment_score: float
    priority: str
    priority_score: float
    priority_reasons: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    department_id: int | None = None
    image_path: str | None = None
    image_metrics: dict[str, Any] = field(default_factory=dict)
    image_summary: str = ""
    duplicates: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def analyse_complaint(
    db: Database | None = None,
    *,
    title: str,
    description: str,
    selected_category: str = "Others",
    latitude: float | None = None,
    longitude: float | None = None,
    image_path: str | None = None,
    check_duplicates: bool = True,
) -> Analysis:
    """Run the full AI pipeline over a complaint."""
    text = f"{title}. {description}".strip()

    predicted_category, confidence, source = classifier.predict_category(text)
    effective_category = selected_category
    if not effective_category or effective_category == "Others":
        effective_category = predicted_category

    sentiment, sentiment_score = analyze_sentiment(text)
    priority, priority_score, reasons = compute_priority(
        text, effective_category, sentiment_score=sentiment_score
    )

    image_metrics: dict[str, Any] = {}
    image_summary = ""
    if image_path:
        image_metrics = image_analysis.assess_image(image_path)
        image_summary = image_analysis.summarize(image_metrics)

    duplicates: list[dict[str, Any]] = []
    if check_duplicates and db is not None and len(description.strip()) > 15:
        duplicates = find_duplicates(
            db,
            description,
            category=effective_category,
            latitude=latitude,
            longitude=longitude,
        )

    return Analysis(
        cleaned_text=clean_text(text),
        predicted_category=predicted_category,
        category_confidence=confidence,
        category_source=source,
        effective_category=effective_category,
        sentiment=sentiment,
        sentiment_score=sentiment_score,
        priority=priority,
        priority_score=priority_score,
        priority_reasons=reasons,
        keywords=extract_keywords(text, top_n=8),
        department_id=department_id_for_category(db, effective_category) if db else None,
        image_path=image_path,
        image_metrics=image_metrics,
        image_summary=image_summary,
        duplicates=duplicates,
    )


def sla_for(priority: str) -> int:
    return sla_hours_for(priority)
