import asyncio
import re
from typing import Optional

from app.core.logging import get_logger
from pymorphy3 import MorphAnalyzer

logger = get_logger(__name__)

morph = MorphAnalyzer()
RUS_VOWELS = set("аеёиоуыэюя")


def _strip_suffix(word: str) -> str:
    """Recursively remove trailing vowels and 'й' from a Russian word."""
    if not word:
        return word
    last = word[-1]
    if last in RUS_VOWELS or last == "й":
        return _strip_suffix(word[:-1])
    return word


def _prepare_keywords_sync(
    query: Optional[str], require_plus: bool
) -> Optional[str]:
    """Synchronous helper to prepare keywords for fulltext search."""
    if not query:
        return None

    tokens = re.findall(r"[а-яa-z0-9]+", query.lower())
    lemmas = []

    for token in tokens:
        parsed = morph.parse(token)
        if not parsed:
            continue
        lemma = parsed[0].normal_form
        if len(lemma) < 3:
            continue

        stem = _strip_suffix(lemma)

        if len(stem) >= 3:
            prefix = "+" if require_plus else ""
            lemmas.append(f"{prefix}{stem}*")

    return " ".join(lemmas) if lemmas else None


async def prepare_keywords(query: Optional[str]) -> Optional[str]:
    """Convert user input into FULLTEXT BOOLEAN MODE string for MySQL."""
    if not query:
        return None
    return await asyncio.to_thread(_prepare_keywords_sync, query, True)


async def prepare_keywords_relaxed(query: Optional[str]) -> Optional[str]:
    """Convert user input into a LESS STRICT FULLTEXT BOOLEAN MODE string for MySQL."""
    if not query:
        return None
    return await asyncio.to_thread(_prepare_keywords_sync, query, False)


def _prepare_item_name_sync(item_name: Optional[str]) -> Optional[list]:
    """Synchronous helper preparing item name stems."""
    if not item_name:
        return None

    tokens = re.findall(r"[а-яa-z0-9]+", item_name.lower())
    stems = []

    for token in tokens:
        parsed = morph.parse(token)
        if not parsed:
            continue
        lemma = parsed[0].normal_form
        if len(lemma) < 2:
            continue

        stem = _strip_suffix(lemma)

        if len(stem) >= 2:
            stems.append(stem)

    return stems if stems else None


async def prepare_item_name(item_name: Optional[str]) -> Optional[list]:
    """Prepare item_name for matching: return list of stems (strings) or None."""
    if not item_name:
        return None
    return await asyncio.to_thread(_prepare_item_name_sync, item_name)


async def filter_products_by_item_name(
    rows: list, item_name: Optional[str]
) -> list:
    """Filter list of product rows (mappings/dicts) by prepared item_name."""
    if not item_name or not rows:
        return rows

    query_stems = await prepare_item_name(item_name)
    if not query_stems:
        return rows

    filtered = []

    for r in rows:
        try:
            prod_name = (
                r.get("name")
                if isinstance(r, dict)
                else getattr(r, "name", "")
            )
        except Exception:
            prod_name = ""

        if not prod_name:
            continue

        prod_name_lower = prod_name.lower()

        # Check that every stem from query_stems appears as substring in product name
        all_present = all(stem in prod_name_lower for stem in query_stems)
        if all_present:
            filtered.append(dict(r) if isinstance(r, dict) else r)

    ### DEBUG ###
    logger.debug(f"FILTERED[0]: {filtered[0] if filtered else None}")
    ### DEBUG ###

    return filtered


def _prepare_color_sync(color: Optional[str]) -> Optional[list]:
    """Synchronous helper preparing color stems."""
    if not color:
        return None

    tokens = re.findall(r"[а-яa-z0-9]+", color.lower())
    stems = []

    for token in tokens:
        parsed = morph.parse(token)
        if not parsed:
            continue
        lemma = parsed[0].normal_form
        if len(lemma) < 2:
            continue

        stem = _strip_suffix(lemma)

        if len(stem) >= 2:
            stems.append(stem)

    return stems if stems else None


async def prepare_color(color: Optional[str]) -> Optional[list]:
    """Prepare color string into normalized stems for matching."""
    if not color:
        return None
    return await asyncio.to_thread(_prepare_color_sync, color)


async def filter_products_by_color(rows: list, color: Optional[str]) -> list:
    """Filter list of product rows by prepared color stems."""

    if not color or not rows:
        return rows

    color_stems = await prepare_color(color)
    if not color_stems:
        return rows

    filtered = []

    for r in rows:
        try:
            prod_color = (
                r.get("color")
                if isinstance(r, dict)
                else getattr(r, "color", "")
            )
        except Exception:
            prod_color = ""

        prod_color_lower = str(prod_color).lower()

        # Check that every stem from color_stems appears as substring in product color field
        if all(stem in prod_color_lower for stem in color_stems):
            filtered.append(dict(r) if isinstance(r, dict) else r)

    ### DEBUG ###
    logger.debug(f"FILTERED[0]: {filtered[0] if filtered else None}")
    ### DEBUG ###

    return filtered
