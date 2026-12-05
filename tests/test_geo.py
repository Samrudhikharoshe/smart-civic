"""Geolocation maths tests."""

from src.geo import format_distance, haversine_km


def test_haversine_zero_distance():
    assert haversine_km(28.6, 77.2, 28.6, 77.2) == 0


def test_haversine_known_distance():
    # Roughly 1.0 km per 0.009 degrees of latitude
    distance = haversine_km(28.6139, 77.2090, 28.6239, 77.2090)
    assert 1.0 < distance < 1.3


def test_format_distance():
    assert format_distance(0.5) == "500 m"
    assert format_distance(2.345) == "2.35 km"
