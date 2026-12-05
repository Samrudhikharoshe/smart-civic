"""Rule-based urgency scoring.

The score blends four transparent signals so the result can be explained to
the user (important for a government-facing system):

* category severity baseline,
* urgency keywords found in the text,
* sentiment of the description,
* community attention (upvotes + duplicate reports).
"""

from __future__ import annotations

from .constants import (
    CATEGORY_SEVERITY,
    PRIORITIES,
    SLA_HOURS_BY_PRIORITY,
    URGENCY_KEYWORDS,
)
from .nlp import extract_keywords, normalize

_EXPECTED_KEYWORD_HITS = 3.0  # hits that fully saturate the keyword signal


def compute_priority(
    text: str,
    category: str,
    sentiment_score: float = 0.0,
    upvotes: int = 0,
    duplicates: int = 0,
) -> tuple[str, float, list[str]]:
    """Return ``(priority, score_0_100, reasons)`` for a complaint."""
    normalized = normalize(text)

    # 1. category baseline (40 %)
    severity = CATEGORY_SEVERITY.get(category, 0.4)
    category_component = severity * 40.0

    # 2. urgency keywords (30 %)
    hits = [word for word in URGENCY_KEYWORDS if word in normalized]
    keyword_weight = sum(URGENCY_KEYWORDS[word] for word in hits)
    keyword_component = min(1.0, keyword_weight / _EXPECTED_KEYWORD_HITS) * 30.0

    # 3. sentiment (15 %) - negative descriptions are treated as more urgent
    negativity = max(0.0, -sentiment_score)  # 0 .. 1
    sentiment_component = negativity * 15.0

    # 4. community attention (15 %)
    attention = min(1.0, (upvotes + 2 * duplicates) / 10.0)
    attention_component = attention * 15.0

    score = round(
        category_component + keyword_component + sentiment_component + attention_component,
        2,
    )
    score = max(0.0, min(100.0, score))

    if score >= 85:
        priority = "Critical"
    elif score >= 65:
        priority = "High"
    elif score >= 40:
        priority = "Medium"
    else:
        priority = "Low"

    reasons: list[str] = [f"Category severity baseline: {severity:.2f}"]
    if hits:
        reasons.append("Urgency terms detected: " + ", ".join(sorted(hits)))
    if negativity > 0.3:
        reasons.append(f"Negative sentiment ({sentiment_score:+.2f})")
    if upvotes or duplicates:
        reasons.append(f"Community attention: {upvotes} upvotes, {duplicates} duplicates")
    if not hits and severity < 0.55:
        reasons.append("No urgency markers found")

    return priority, score, reasons


def sla_hours_for(priority: str) -> int:
    return SLA_HOURS_BY_PRIORITY.get(priority, 72)


def priority_rank(priority: str) -> int:
    try:
        return PRIORITIES.index(priority)
    except ValueError:
        return 1


def suggested_keywords(text: str, limit: int = 6) -> list[str]:
    return extract_keywords(text, top_n=limit)
