"""
backend/data/district_geodata.py
----------------------------------
Helper to load GeoJSON data from district_geodata.json.
"""

from __future__ import annotations

import json
import os
from typing import Any

_GEODATA: dict | None = None
_DATA_PATH = os.path.join(os.path.dirname(__file__), "district_geodata.json")


def _load() -> dict:
    global _GEODATA
    if _GEODATA is None:
        with open(_DATA_PATH, encoding="utf-8") as f:
            _GEODATA = json.load(f)
    return _GEODATA


def get_field_geodata(field_id: str) -> dict[str, Any] | None:
    """Return the GeoJSON geometry dict for a field, or None if not found."""
    geo = _load()
    for feature in geo["fields"]["features"]:
        if feature["properties"]["field_id"] == field_id:
            return feature["geometry"]
    return None


def get_district_boundary(district: str) -> dict[str, Any] | None:
    """Return the GeoJSON geometry for a district boundary."""
    geo = _load()
    for feature in geo["district_boundaries"]["features"]:
        if feature["properties"]["district"].lower() == district.lower():
            return feature["geometry"]
    return None


def get_all_field_features() -> list[dict]:
    """Return all field GeoJSON Feature dicts."""
    return _load()["fields"]["features"]
