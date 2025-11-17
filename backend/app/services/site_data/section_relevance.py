"""
Helpers to find most relevant site sections from site_map for given keywords.
"""

import re
from typing import Any, Dict, List, Optional, Tuple

from app.core.logging import get_logger

logger = get_logger(__name__)


def _flatten_nodes(
    items: List[Dict[str, Any]], parent_path: List[Dict[str, Any]] = None
) -> List[Dict[str, Any]]:
    """Flatten nested site_map into list of nodes with name and url."""
    out: List[Dict[str, Any]] = []
    if parent_path is None:
        parent_path = []

    for it in items:
        name = (it.get("name") or "").strip()
        url = it.get("url") or ""
        out.append(
            {"name": name, "url": url, "children": it.get("children") or []}
        )
        children = it.get("children") or []
        if children:
            out.extend(_flatten_nodes(children, parent_path + [it]))
    return out


def _tokenize(text: Optional[str]) -> List[str]:
    if not text:
        return []
    # simple tokenization: split by non-word chars and remove short tokens
    tokens = [t.lower() for t in re.split(r"\W+", text) if t and len(t) > 1]
    return tokens


def find_relevant_sections(
    site_map: Any, keywords: Optional[str], top_n: int = 5
) -> Optional[List[Dict[str, str]]]:
    """
    Return a list of top_n sections (dicts with name,url) most relevant to keywords.
    Uses simple token overlap scoring against node `name` fields.
    """
    if not site_map or not keywords:
        return None

    # Normalize root to list
    root = site_map if isinstance(site_map, list) else [site_map]
    nodes = _flatten_nodes(root)
    kw_tokens = _tokenize(keywords)
    if not kw_tokens:
        return None

    scored: List[Tuple[int, Dict[str, str]]] = []
    for node in nodes:
        name = (node.get("name") or "").lower()
        score = 0
        for tk in kw_tokens:
            if tk in name:
                score += 1
        if score > 0:
            scored.append(
                (score, {"name": node.get("name"), "url": node.get("url")})
            )

    if not scored:
        return None

    # sort by score desc, keep original relative order for ties
    scored.sort(key=lambda x: x[0], reverse=True)
    result = [item for _, item in scored[:top_n]]
    logger.debug("Relevant sections", extra={"result": result})
    return result
