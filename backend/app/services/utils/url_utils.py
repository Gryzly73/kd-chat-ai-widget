"""URL helper utilities used across services.

Keep functions simple and pure: they do not read global settings by default
and accept `assets_base_url` as an argument so callers can pass config.
"""

from typing import Optional


def is_external_url(url: Optional[str]) -> bool:
    """Return True if `url` is absolute/external (http(s) or protocol-relative)."""
    return bool(url) and (
        url.startswith("http://")
        or url.startswith("https://")
        or url.startswith("//")
    )


def build_asset_url(
    path: Optional[str], assets_base_url: str, prefix: Optional[str] = None
) -> Optional[str]:
    """Normalize internal asset paths into full URLs using `assets_base_url`.

    - Returns the original `path` if it's empty/None or already external.
    - If `prefix` is provided, it's appended to the base before joining the path.
    """
    if not path:
        return path
    if is_external_url(path):
        return path
    base = assets_base_url.rstrip("/")
    if prefix:
        base = f"{base}/{prefix.strip('/')}"
    if path.startswith("/"):
        return f"{base}{path}"
    return f"{base}/{path}"
