"""
Service for searching products in MySQL database
"""

from typing import Any, Dict, List

from app.core.logging import get_logger
from app.repositories.product_repository import product_repository
from app.schemas.chat import ProductCard
from app.services.asset_url_service import asset_url_service
from app.services.utils.keywords import (
    filter_products_by_color,
    filter_products_by_item_name,
)
from sqlalchemy.ext.asyncio import AsyncSession

logger = get_logger(__name__)


class ProductMapper:
    """Convert a DB mapping/row into a `ProductCard` instance."""

    @staticmethod
    def map_row(row: Dict[str, Any]) -> ProductCard:
        return ProductCard(
            id=str(row["id"]),
            name=row["name"],
            image_url=asset_url_service.image_url(row.get("image_url_small")),
            price=float(row["price"]),
            color=(row.get("color") if row.get("color") else None),
            product_url=asset_url_service.product_url(row.get("url")),
            category=(row.get("category") if row.get("category") else None),
        )


class ProductService:
    """Service for product search operations (delegates SQL building)."""

    async def search_products(
        self,
        db: AsyncSession,
        query_params: Dict[str, Any],
        relaxed_on_empty: bool = False,
    ) -> List[ProductCard]:
        # Delegate SQL building and DB execution to repository
        rows = await product_repository.find_products(
            db, query_params, relaxed_on_empty
        )

        # Optional verification by item_name if provided
        item_name = query_params.get("item_name")
        if item_name:
            rows = await filter_products_by_item_name(rows, item_name)

        # Optional verification/filter by color (post-filter for safety)
        color = query_params.get("color")
        if color:
            rows = await filter_products_by_color(rows, color)

        products: List[ProductCard] = [
            ProductMapper.map_row(row) for row in rows
        ]

        logger.info(
            f"Found {len(products)} products for query: {query_params}"
        )
        ### DEBUG ###
        logger.debug(f"Products[0]: {products[0] if products else None}")
        ### DEBUG ###
        return products


# Singleton instance
product_service = ProductService()
