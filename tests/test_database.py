"""End-to-end database + service tests on SQLite."""

from src import auth, services
from src.ai_engine import analyse_complaint


def test_schema_created(db):
    tables = set(db.table_names())
    assert {"users", "departments", "complaints", "complaint_updates", "feedback"} <= tables


def test_register_and_authenticate(db):
    user_id = auth.register(db, "Test User", "test@example.com", "secret123", phone="123")
    assert user_id > 0
    assert auth.authenticate(db, "test@example.com", "secret123") is not None
    assert auth.authenticate(db, "test@example.com", "wrong") is None


def test_duplicate_email_rejected(db):
    auth.register(db, "A", "dup@example.com", "secret123")
    try:
        auth.register(db, "B", "dup@example.com", "secret123")
    except ValueError:
        return
    raise AssertionError("duplicate e-mail should raise ValueError")


def _create(db, user_id, title, description, category="Garbage & Sanitation"):
    analysis = analyse_complaint(
        db,
        title=title,
        description=description,
        selected_category=category,
        latitude=28.61,
        longitude=77.20,
        check_duplicates=False,
    )
    return services.create_complaint(
        db,
        user_id=user_id,
        title=title,
        description=description,
        category=analysis.effective_category,
        analysis=analysis,
        latitude=28.61,
        longitude=77.20,
        address="Test Street",
    )


def test_create_and_fetch_complaint(db):
    user_id = auth.register(db, "Citizen", "c@example.com", "secret123")
    complaint_id = _create(db, user_id, "Garbage pile", "Overflowing garbage bin attracting animals")
    complaint = services.get_complaint(db, complaint_id)
    assert complaint is not None
    assert complaint["user_id"] == user_id
    assert complaint["priority"] in {"Low", "Medium", "High", "Critical"}
    assert complaint["department"]  # routed to a department


def test_status_update_and_timeline(db):
    user_id = auth.register(db, "Citizen2", "c2@example.com", "secret123")
    complaint_id = _create(db, user_id, "Street light", "The street light is not working at night")
    services.update_status(db, complaint_id, "In Progress", note="Team assigned", updated_by=user_id)
    services.update_status(
        db, complaint_id, "Resolved", note="Fixed", updated_by=user_id, resolution_note="Bulb replaced"
    )
    updates = services.get_updates(db, complaint_id)
    statuses = [u["status"] for u in updates]
    assert "In Progress" in statuses
    assert "Resolved" in statuses
    assert services.get_complaint(db, complaint_id)["resolved_at"] is not None


def test_upvote_increments(db):
    user_id = auth.register(db, "Citizen3", "c3@example.com", "secret123")
    complaint_id = _create(db, user_id, "Pothole", "Deep pothole causing accidents at night")
    services.upvote(db, complaint_id)
    assert services.get_complaint(db, complaint_id)["upvotes"] == 1


def test_feedback(db):
    user_id = auth.register(db, "Citizen4", "c4@example.com", "secret123")
    complaint_id = _create(db, user_id, "Water leak", "Pipe leaking continuously wasting water")
    services.update_status(db, complaint_id, "Resolved", updated_by=user_id)
    services.add_feedback(db, complaint_id, user_id=user_id, rating=5, comment="Quick fix")
    feedback = services.get_feedback(db, complaint_id)
    assert feedback and feedback[0]["rating"] == 5


def test_dashboard_stats(db):
    user_id = auth.register(db, "Citizen5", "c5@example.com", "secret123")
    _create(db, user_id, "Issue A", "Broken footpath near the school entrance")
    _create(db, user_id, "Issue B", "Street light flickering all night")
    stats = services.dashboard_stats(db)
    assert stats["total"] == 2
    assert stats["open"] >= 1
    assert isinstance(stats["by_category"], dict)


def test_search_and_filters(db):
    user_id = auth.register(db, "Citizen6", "c6@example.com", "secret123")
    _create(db, user_id, "Noise issue", "Loud speakers playing late at night")
    _create(db, user_id, "Water issue", "No water supply since three days")
    water = services.list_complaints(db, search="water")
    assert len(water) == 1
    assert "Water" in water[0]["title"]
