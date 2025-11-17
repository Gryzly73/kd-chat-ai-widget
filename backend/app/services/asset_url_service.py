"""
Service for building asset URLs for products and images.

This centralizes URL construction so other services depend on
an abstraction instead of calling `build_asset_url`/`settings` directly.
"""

from typing import Optional

from app.core.config import settings
from app.services.utils.url_utils import build_asset_url, is_external_url


class AssetUrlService:
    """Helper to build product and image asset URLs."""

    def is_external(self, url: Optional[str]) -> bool:
        return is_external_url(url)

    def product_url(self, product_url: Optional[str]) -> Optional[str]:
        if not product_url:
            return None
        return build_asset_url(
            product_url, settings.global_.assets_base_url, prefix="product"
        )

    def image_url(self, image_url: Optional[str]) -> Optional[str]:
        if not image_url:
            return None
        return build_asset_url(image_url, settings.global_.assets_base_url)


# Module-level instance for simple use; DI can create its own if needed.
asset_url_service = AssetUrlService()
