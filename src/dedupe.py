"""Duplicate / near-duplicate complaint detection.

Similarity combines TF-IDF cosine similarity of the complaint text with the
geographic distance between the reports.  Only *open* complaints are compared
so that a resolved issue does not block a genuinely new report.
"""

from __future__ import annotations

from typing import Any

from .constants import OPEN_STATUSES
from .database import Database
from .geo import haversine_km
from .nlp import clean_text

try:  # pragma: no cover - import guard
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    _SKLEARN_AVAILABLE = True
except Exception:  # pragma: no cover
    _SKLEARN_AVAILABLE = False


def find_duplicates(
    db: Database,
    description: str,
    category: str | None = None,
    latitude: float | None = None,
    longitude: float | None = None,
    radius_km: float = 1.0,
    threshold: float = 0.55,
    exclude_id: int | None = None,
    limit: int = 5,
) -> list[dict[str, Any]]:
    """Return open complaints that look like duplicates of the new report."""
    if not _SKLEARN_AVAILABLE or not description.strip():
        return []

    placeholders = ", ".join([db.placeholder] * len(OPEN_STATUSES))
    sql = (
        "SELECT complaint_id, title, description, category, latitude, longitude, created_at "
        f"FROM complaints WHERE status IN ({placeholders})"
    )
    params: list[Any] = list(OPEN_STATUSES)
    if category:
        sql += f" AND category = {db.placeholder}"
        params.append(category)

    candidates = db.query(sql, params)
    if exclude_id is not None:
        candidates = [c for c in candidates if c["complaint_id"] != exclude_id]
    if not candidates:
        return []

    corpus = [clean_text(description)] + [
        clean_text(f"{row['title']} {row['description']}") for row in candidates
    ]
    try:
        matrix = TfidfVectorizer(min_df=1, ngram_range=(1, 2)).fit_transform(corpus)
    except ValueError:
        return []
    similarities = cosine_similarity(matrix[0:1], matrix[1:]).flatten()

    matches: list[dict[str, Any]] = []
    for row, similarity in zip(candidates, similarities):
        distance = None
        if None not in (latitude, longitude) and None not in (row["latitude"], row["longitude"]):
            distance = haversine_km(latitude, longitude, row["latitude"], row["longitude"])
        geo_ok = distance is not None and distance <= radius_km
        no_geo = distance is None
        if similarity >= threshold and (geo_ok or no_geo):
            matches.append(
                {
                    "complaint_id": row["complaint_id"],
                    "title": row["title"],
                    "category": row["category"],
                    "similarity": round(float(similarity), 3),
                    "distance_km": None if distance is None else round(distance, 2),
                    "created_at": row["created_at"],
                }
            )
    matches.sort(key=lambda item: item["similarity"], reverse=True)
    return matches[:limit]
