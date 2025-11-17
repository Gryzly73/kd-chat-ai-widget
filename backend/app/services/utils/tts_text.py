"""Utilities for preparing text before text-to-speech synthesis."""

from __future__ import annotations

import re

_HTTP_LINK_IN_PARENS_PATTERN = re.compile(r"\(https?://[^)]+\)")


def clean_tts_text(text: str) -> str:
    """Remove parenthesized HTTP(S) links from TTS text."""
    if not text:
        return text

    cleaned = _HTTP_LINK_IN_PARENS_PATTERN.sub("", text)
    # Collapse duplicate whitespace introduced by removals
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    return cleaned.strip()


__all__ = ["clean_tts_text"]
