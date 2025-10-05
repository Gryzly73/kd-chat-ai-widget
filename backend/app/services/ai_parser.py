"""Utilities to parse and normalize AI responses and product cards.

Centralizes JSON extraction, Pydantic validation and product card normalization
so callers don't duplicate parsing logic.
"""

import json
import re
from typing import Any, Dict, List, Optional, Union

from pydantic import ValidationError

from app.schemas.ai_response import AIResponse
from app.schemas.chat import ProductCard


def extract_json_from_text(text: str) -> Optional[str]:
    """Extract first JSON object from mixed text, or return None."""
    m = re.search(r"\{[\s\S]*\}\s*$", text)
    if m:
        return m.group(0)
    m = re.search(r"\{", text)
    if not m:
        return None
    start = m.start()
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    return None


def parse_product_cards(raw_cards: Any) -> List[ProductCard]:
    """Normalize raw product cards into a list of `ProductCard` models.

    Invalid cards are skipped with a warning (caller may log the issue).
    """
    cards: List[ProductCard] = []
    if not raw_cards or not isinstance(raw_cards, list):
        return cards
    for pc in raw_cards:
        if isinstance(pc, ProductCard):
            cards.append(pc)
        elif isinstance(pc, dict):
            try:
                cards.append(ProductCard(**pc))
            except Exception:
                # Skip invalid card
                continue
    return cards


def parse_ai_response(response_text: str) -> Union[AIResponse, Dict[str, Any]]:
    """Parse mixed AI response text into either `AIResponse` or a dict.

    - If the AI produced a navigation object (dict with 'name'/'url' or
      'navigation' key) the raw dict is returned.
    - If AI response validates against `AIResponse`, the model instance is
      returned.
    - Otherwise a best-effort dict with at least `text` field is returned.
    """
    # First try direct JSON parse
    try:
        parsed = json.loads(response_text)
    except json.JSONDecodeError:
        json_block = extract_json_from_text(response_text)
        if json_block:
            try:
                parsed = json.loads(json_block)
            except json.JSONDecodeError:
                parsed = {"text": response_text}
        else:
            parsed = {"text": response_text}

    # If navigation-like object, return raw dict so callers can handle it
    if isinstance(parsed, dict) and (
        ("name" in parsed and "url" in parsed)
        or (
            "navigation" in parsed
            and isinstance(parsed.get("navigation"), dict)
        )
    ):
        return parsed

    # Try to validate into AIResponse
    try:
        ai_resp = AIResponse(**parsed) if isinstance(parsed, dict) else None
        if ai_resp:
            return ai_resp
    except ValidationError:
        # fall through to best-effort dict
        pass

    # Ensure minimal dict shape
    if isinstance(parsed, dict) and parsed.get("text"):
        parsed.setdefault("products_query", None)
        parsed.setdefault("navigation", None)
        parsed.setdefault("product_cards", None)
        return parsed

    return {
        "text": response_text,
        "products_query": None,
        "navigation": None,
        "product_cards": None,
    }
