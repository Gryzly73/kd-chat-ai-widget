"""
Service for searching products in MySQL database
"""

from typing import Any, Dict, List, Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.chat import ProductCard

logger = get_logger(__name__)


class ProductService:
    """Service for product search operations"""

    def _is_external_url(self, url: Optional[str]) -> bool:
        """
        Return True if `url` is absolute/external (http(s) or protocol-relative).
        """
        return bool(url) and (
            url.startswith("http://")
            or url.startswith("https://")
            or url.startswith("//")
        )

    def _product_url_handler(self, product_url: str) -> Optional[str]:
        """
        Handle product URL.
        """
        if not product_url:
            return None

        # If URL is external, return as-is
        if self._is_external_url(product_url):
            return product_url

        # Otherwise, build correct internal product URL
        path = f"{settings.global_.assets_base_url.rstrip('/')}/product"
        if product_url.startswith("/"):
            product_url_corrected = f"{path}{product_url}"
        else:
            product_url_corrected = f"{path}/{product_url}"
        return product_url_corrected

    def _image_url_handler(self, image_url: str) -> Optional[str]:
        """
        Handle image URL.
        """
        if not image_url:
            return None

        # If image URL is external, return as-is
        if self._is_external_url(image_url):
            return image_url

        path = settings.global_.assets_base_url.rstrip("/")
        if image_url.startswith("/"):
            image_url_corrected = f"{path}{image_url}"
        else:
            image_url_corrected = f"{path}/{image_url}"
        return image_url_corrected

    async def search_products(
        self, db: AsyncSession, query_params: Dict[str, Any]
    ) -> List[ProductCard]:
        """
        Search for products in the MySQL database based on query parameters.
        """
        sql_query_parts = [
            "SELECT c.id, c.name, c.url, c.short, c.price, ctg.name "
            "AS category, "
            "(SELECT gal.image_small FROM gallery gal WHERE gal.ids = c.id AND gal.show = 1 ORDER BY gal.id ASC LIMIT 1) "
            "AS image_url_small "
            "FROM catalog c "
            "LEFT JOIN category ctg ON c.category_id = ctg.id "
            "WHERE 1=1"
        ]

        # Only include products with positive stock and other quantity
        sql_query_parts.append(
            "AND (c.stock > 0 OR c.stock_shops > 0 OR c.other > 0)"
        )
        # Exclude products that do not have a valid small image in gallery
        sql_query_parts.append(
            "AND EXISTS (SELECT 1 FROM gallery gal WHERE gal.ids = c.id AND gal.show = 1 AND gal.image_small IS NOT NULL AND gal.image_small <> '')"
        )
        params: Dict[str, Any] = {}

        if price_min := query_params.get("price_min"):
            sql_query_parts.append("AND c.price >= :price_min")
            params["price_min"] = price_min
        if price_max := query_params.get("price_max"):
            sql_query_parts.append("AND c.price <= :price_max")
            params["price_max"] = price_max

        keywords = query_params.get("keywords")
        used_fulltext = False
        if keywords:
            # Prefer FULLTEXT boolean search on name and short columns if supported by the DB.
            sql_query_parts.append(
                "AND MATCH(c.name, c.short) AGAINST(:ft_keywords IN BOOLEAN MODE)"
            )
            params["ft_keywords"] = keywords
            used_fulltext = True

        # Pagination / limit support
        if limit := query_params.get("limit"):
            try:
                limit_int = int(limit)
                sql_query_parts.append(f"LIMIT {limit_int}")
            except Exception:
                # ignore invalid limit
                pass

        sql_query = " ".join(sql_query_parts)
        logger.info(f"Executing MySQL query: {sql_query} with params {params}")

        try:
            result = await db.execute(text(sql_query), params)
            rows = result.mappings().all()
        except Exception as e:
            # If fulltext search fails at execution (e.g., no FULLTEXT index),
            # fall back to LIKE search for keywords.
            logger.warning(
                "Primary MySQL query failed, attempting fallback search",
                error=str(e),
                query_params=query_params,
            )
            if keywords and used_fulltext:
                # rebuild query using LIKE
                sql_query_parts = [
                    part
                    for part in sql_query_parts
                    if "MATCH(c.name, c.short)" not in part
                ]
                sql_query_parts.append(
                    "AND (c.name LIKE :keywords OR c.short LIKE :keywords)"
                )
                params = {
                    k: v for k, v in params.items() if k != "ft_keywords"
                }
                params["keywords"] = f"%{keywords}%"
                sql_query = " ".join(sql_query_parts)
                logger.info(
                    f"Executing fallback MySQL query: {sql_query} with params {params}"
                )
                result = await db.execute(text(sql_query), params)
                rows = result.mappings().all()
            else:
                logger.error(
                    f"Error searching products in MySQL: {e}",
                    query_params=query_params,
                )
                raise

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
                    product_url=self._product_url_handler(row.get("url")),
                    category=(
                        row.get("category") if row.get("category") else None
                    ),
                )
            )

        logger.info(
            f"Found {len(products)} products for query: {query_params}"
        )
        return products


# Singleton instance
product_service = ProductService()
