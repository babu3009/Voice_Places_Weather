"""Utilities to detect 'current location' style phrases in user input."""

from __future__ import annotations

import re


_PHRASES = {
    "current location",
    "my location",
    "my current location",
    "near me",
    "around me",
    "nearby",
    "here",
    "where i am",
    "this location",
    "current place",
    "my place",
}


def is_current_location_phrase(name: str) -> bool:
    """Return True if the phrase indicates the user's current location.

    Performs case-insensitive comparison against a curated set of common phrases.
    Trims extra whitespace and strips simple trailing punctuation.
    """
    if not name:
        return False
    normalized = re.sub(r"[\s\t\n\r]+", " ", name).strip().lower()
    normalized = normalized.rstrip(".?!,")
    return normalized in _PHRASES
