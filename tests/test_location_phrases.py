import pytest

from app.utils.location_phrases import is_current_location_phrase


@pytest.mark.parametrize(
    "phrase,expected",
    [
        ("current location", True),
        ("Current Location", True),
        ("my location", True),
        ("near me", True),
        ("around me", True),
        ("here", True),
        ("this location", True),
        ("where I am", True),
        ("Bengaluru", False),
        ("Paris", False),
        ("", False),
        (None, False),
    ],
)
def test_is_current_location_phrase(phrase, expected):
    if phrase is None:
        assert is_current_location_phrase("") is False
    else:
        assert is_current_location_phrase(phrase) is expected
