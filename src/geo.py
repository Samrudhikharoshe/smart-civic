"""Geolocation helpers: distance maths and optional OpenStreetMap geocoding."""

from __future__ import annotations

import math

from . import config

_EARTH_RADIUS_KM = 6371.0088


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two coordinates, in kilometres."""
    if None in (lat1, lon1, lat2, lon2):
        return float("inf")
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    return 2 * _EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def format_distance(km: float) -> str:
    if km == float("inf"):
        return "unknown"
    if km < 1:
        return f"{km * 1000:.0f} m"
    return f"{km:.2f} km"


def geocode(address: str) -> tuple[float, float] | None:
    """Forward-geocode an address to ``(lat, lon)`` (needs ``GEOCODER=nominatim``)."""
    if not address or config.SETTINGS.geocoder != "nominatim":
        return None
    try:  # pragma: no cover - network dependent
        import requests

        response = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": address, "format": "json", "limit": 1},
            headers={"User-Agent": "smart-civic/1.0"},
            timeout=8,
        )
        response.raise_for_status()
        payload = response.json()
        if payload:
            return float(payload[0]["lat"]), float(payload[0]["lon"])
    except Exception:  # noqa: BLE001 - fail soft, fall back to manual coords
        return None
    return None


def reverse_geocode(lat: float, lon: float) -> str | None:
    """Best-effort reverse geocoding to a human readable address."""
    if config.SETTINGS.geocoder != "nominatim":
        return None
    try:  # pragma: no cover - network dependent
        import requests

        response = requests.get(
            "https://nominatim.openstreetmap.org/reverse",
            params={"lat": lat, "lon": lon, "format": "json"},
            headers={"User-Agent": "smart-civic/1.0"},
            timeout=8,
        )
        response.raise_for_status()
        return response.json().get("display_name")
    except Exception:  # noqa: BLE001
        return None


def default_center() -> tuple[float, float]:
    return config.SETTINGS.default_lat, config.SETTINGS.default_lon
