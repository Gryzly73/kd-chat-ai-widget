"""Loader and cache for site_map.json used to validate navigation targets.

Provides async `get_site_map()` which returns parsed JSON (list/dict).
"""

import json
from pathlib import Path
from typing import Any, Dict

import aiofiles

from app.core.config import settings
from app.core.logging import get_logger
from app.services.utils.url_utils import build_asset_url

logger = get_logger(__name__)


_CACHE: Any = None


def _link_url_handler(link_url: str) -> str:
    """Normalize link URL using shared url utils."""
    return build_asset_url(link_url, settings.global_.assets_base_url)


async def get_site_map() -> Any:
    """Return parsed site_map.json with simple in-memory caching.

    Also normalizes any `url` or `link` fields found in the site map by
    converting internal paths to full URLs using `assets_base_url`.
    """
    global _CACHE
    if _CACHE is not None:
        return _CACHE

    try:
        base = Path(__file__).resolve().parent
        file_path = base / "site_map.json"
        async with aiofiles.open(file_path, "r", encoding="utf-8") as f:
            content = await f.read()
        parsed = json.loads(content)

        # Normalize known link fields in-place for dicts/lists
        def _normalize_item(item: Any) -> Any:
            if isinstance(item, dict):
                for k, v in item.items():
                    if k in ("url", "link") and isinstance(v, str):
                        item[k] = _link_url_handler(v)
                    else:
                        item[k] = _normalize_item(v)
                return item
            if isinstance(item, list):
                return [_normalize_item(i) for i in item]
            return item

        _CACHE = _normalize_item(parsed)
        logger.info("Loaded site_map.json", extra={"path": str(file_path)})
        ### for debug
        # logger.info(f"Loaded site_map: {_CACHE}")
    except Exception as e:
        logger.exception(
            "Failed to load site_map.json", extra={"error": str(e)}
        )
        _CACHE = None
    return _CACHE
