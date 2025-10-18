import pytest

from app.services.google.logic import haversine_distance


def test_haversine_distance_basic():
    # Same point distance should be 0
    assert haversine_distance(0,0,0,0) == 0

    # Rough check: ~111km per degree latitude
    d = haversine_distance(0,0,1,0)
    assert 110_000 < d < 112_500
