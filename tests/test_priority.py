"""Priority engine tests."""

from src.priority import compute_priority, sla_hours_for


def test_critical_for_life_threatening():
    priority, score, reasons = compute_priority(
        "Emergency! A child was injured by an open manhole, danger to life",
        "Public Safety",
        sentiment_score=-0.8,
    )
    assert priority in {"Critical", "High"}
    assert score > 60
    assert reasons


def test_low_priority_for_minor_issue():
    priority, score, _ = compute_priority(
        "Minor cleanliness could be improved here",
        "Others",
        sentiment_score=0.0,
    )
    assert priority == "Low"
    assert score < 40


def test_community_attention_raises_score():
    _, base, _ = compute_priority("Pothole on the road", "Roads & Potholes")
    _, boosted, _ = compute_priority(
        "Pothole on the road", "Roads & Potholes", upvotes=10, duplicates=3
    )
    assert boosted > base


def test_sla_mapping():
    assert sla_hours_for("Critical") == 6
    assert sla_hours_for("Low") > sla_hours_for("High")
