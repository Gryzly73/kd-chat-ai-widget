"""
Service for searching products in MySQL database
"""

from typing import Any, Dict, List, Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.chat import ProductCard
from app.services.product_sql_query import ProductSQLQueryBuilder
from app.services.utils.keywords import (
    filter_products_by_color,
    filter_products_by_item_name,
)
from app.services.utils.url_utils import build_asset_url, is_external_url

logger = get_logger(__name__)


class ProductService:
    """Service for product search operations (delegates SQL building)."""

    def _is_external_url(self, url: Optional[str]) -> bool:
        return is_external_url(url)

    def _product_url_handler(self, product_url: str) -> Optional[str]:
        if not product_url:
            return None
        return build_asset_url(
            product_url, settings.global_.assets_base_url, prefix="product"
        )

    def _image_url_handler(self, image_url: str) -> Optional[str]:
        if not image_url:
            return None
        return build_asset_url(image_url, settings.global_.assets_base_url)

    async def search_products(
        self, db: AsyncSession, query_params: Dict[str, Any]
    ) -> List[ProductCard]:
        builder = ProductSQLQueryBuilder()
        builder.build_base()
        builder.add_stock_and_image_filters()
        builder.add_price_filters(query_params)

        keywords = query_params.get("keywords")
        used_fulltext = False
        keywords_clause_index: Optional[int] = None
        if keywords:
            keywords_clause_index = builder.add_keywords_filter(keywords)
            used_fulltext = keywords_clause_index is not None

        builder.add_limit(query_params)

        sql_query = builder.to_query()
        logger.info(
            f"Executing MySQL query: {sql_query} with params {builder.params}"
        )

        try:
            result = await db.execute(text(sql_query), builder.params)
            rows = result.mappings().all()
            ### DEBUG ###
            logger.debug(f"SQL query result[0]: {rows[0] if rows else None}")
            ### DEBUG ###
        except Exception as e:
            logger.warning(
                "Primary MySQL query failed, attempting fallback search",
                error=str(e),
                query_params=query_params,
            )
            if (
                keywords
                and used_fulltext
                and keywords_clause_index is not None
            ):
                builder.sql_parts[keywords_clause_index] = (
                    "AND (c.name LIKE :keywords OR c.short LIKE :keywords)"
                )
                if "ft_keywords" in builder.params:
                    builder.params.pop("ft_keywords")
                builder.params["keywords"] = f"%{keywords}%"
                sql_query = builder.to_query()
                logger.info(
                    f"Executing fallback MySQL query: {sql_query} with params {builder.params}"
                )
                result = await db.execute(text(sql_query), builder.params)
                rows = result.mappings().all()
            else:
                logger.error(
                    f"Error searching products in MySQL: {e}",
                    query_params=query_params,
                )
                raise

        # Optional verification by item_name if provided
        item_name = query_params.get("item_name")
        if item_name:
            rows = filter_products_by_item_name(rows, item_name)

        # Optional verification/filter by color (post-filter for safety)
        color = query_params.get("color")
        if color:
            rows = filter_products_by_color(rows, color)

        products: List[ProductCard] = []
        for row in rows:
            products.append(
                ProductCard(
                    id=str(row["id"]),
                    name=row["name"],
                    image_url=self._image_url_handler(
                        row.get("image_url_small")
                    ),
                    price=float(row["price"]),
                    color=(row.get("color") if row.get("color") else None),
                    product_url=self._product_url_handler(row.get("url")),
                    category=(
                        row.get("category") if row.get("category") else None
                    ),
                )
            )

        logger.info(
            f"Found {len(products)} products for query: {query_params}"
        )
        ### DEBUG ###
        logger.debug(f"Products[0]: {products[0] if products else None}")
        ### DEBUG ###
        return products


# Singleton instance
product_service = ProductService()
