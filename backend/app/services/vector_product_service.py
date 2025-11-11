"""
Service for vector-based product search using Qdrant and hybrid search
"""

import asyncio
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.chat import ProductCard
from app.services.utils.url_utils import build_asset_url, is_external_url

logger = get_logger(__name__)

# Add scripts directory to path for importing FullCharacteristicsHybridSearch
scripts_path = Path(__file__).parent.parent.parent.parent / "scripts"
if str(scripts_path) not in sys.path:
    sys.path.insert(0, str(scripts_path))


class VectorProductService:
    """Service for vector-based product search using hybrid search (Qdrant + BM25)."""

    def __init__(self):
        self._searcher = None
        self._initialized = False

    def _get_searcher(self):
        """Lazy initialization of FullCharacteristicsHybridSearch."""
        if self._searcher is None:
            try:
                from scripts.yandexgpt.search.search_products_full_characteristics_hybrid import (
                    FullCharacteristicsHybridSearch,
                )

                # Get configuration from settings
                qdrant_url = getattr(settings, "search", None)
                if qdrant_url and hasattr(settings.search, "qdrant_url"):
                    qdrant_url = settings.search.qdrant_url
                else:
                    qdrant_url = "http://localhost:6333"

                vector_weight = 0.7
                bm25_weight = 0.3
                semantic_threshold = 0.6

                if hasattr(settings, "search"):
                    if hasattr(settings.search, "vector_weight"):
                        vector_weight = settings.search.vector_weight
                    if hasattr(settings.search, "bm25_weight"):
                        bm25_weight = settings.search.bm25_weight
                    if hasattr(settings.search, "semantic_threshold"):
                        semantic_threshold = settings.search.semantic_threshold

                self._searcher = FullCharacteristicsHybridSearch(
                    qdrant_url=qdrant_url,
                    vector_weight=vector_weight,
                    bm25_weight=bm25_weight,
                    semantic_threshold=semantic_threshold,
                )

                # Test Qdrant connection
                if not self._searcher.test_qdrant_connection():
                    logger.warning(
                        "Qdrant connection failed, vector search may not work"
                    )
                else:
                    logger.info("Vector search service initialized successfully")

                self._initialized = True
            except Exception as e:
                logger.exception(f"Failed to initialize vector search service: {e}")
                self._searcher = None
                self._initialized = False

        return self._searcher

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

    def _convert_to_product_cards(
        self, search_results: List[Dict[str, Any]]
    ) -> List[ProductCard]:
        """Convert search results to ProductCard format using payload data only."""
        products: List[ProductCard] = []

        for result in search_results:
            try:
                # Extract product data from payload
                payload = result.get("payload", {})
                if not payload:
                    continue

                product_id = str(payload.get("product_id", ""))
                if not product_id:
                    continue

                products.append(
                    ProductCard(
                        id=product_id,
                        name=payload.get("product_name", ""),
                        image_url=None,  # Will be fetched from MySQL if available
                        price=0.0,  # Will be fetched from MySQL if available
                        color=payload.get("color"),
                        product_url=None,  # Will be fetched from MySQL if available
                        category=payload.get("category_name"),
                    )
                )
            except Exception as e:
                logger.warning(
                    f"Failed to convert search result to ProductCard: {e}",
                    extra={"result": result},
                )
                continue

        return products

    async def search_products(
        self, query_params: Dict[str, Any], mysql_db_provider=None
    ) -> tuple[List[ProductCard], Optional[float], Optional[float], Optional[float]]:
        """
        Search products using vector search.

        Args:
            query_params: Query parameters (keywords, limit, etc.)
            mysql_db_provider: Optional MySQL database provider for fetching full product data

        Returns:
            Tuple of (products, search_time, vector_score, bm25_score)
        """
        searcher = self._get_searcher()
        if not searcher:
            logger.warning("Vector search service not available, returning empty results")
            return [], None, None, None

        try:
            # Extract query parameters
            user_query = query_params.get("keywords", "")
            if not user_query:
                logger.warning("No keywords provided for vector search")
                return [], None, None, None

            limit = query_params.get("limit", 10)

            # Run async search directly
            search_result = await searcher.search(user_query, limit=limit)

            # Extract results and metrics
            results = search_result.get("results", [])
            search_time = search_result.get("search_time")
            
            # Get average scores from results
            vector_scores = [r.get("vector_score", 0.0) for r in results if r.get("vector_score")]
            bm25_scores = [r.get("bm25_score", 0.0) for r in results if r.get("bm25_score")]
            
            avg_vector_score = sum(vector_scores) / len(vector_scores) if vector_scores else None
            avg_bm25_score = sum(bm25_scores) / len(bm25_scores) if bm25_scores else None

            # Convert to ProductCard format
            # First, extract product IDs from results
            product_ids = []
            product_data_map = {}
            for result in results:
                payload = result.get("payload", {})
                product_id = payload.get("product_id")
                if product_id:
                    product_ids.append(str(product_id))
                    product_data_map[str(product_id)] = payload

            # Fetch full product data from MySQL if provider is available
            product_cards = []
            if mysql_db_provider and product_ids:
                try:
                    from sqlalchemy import text
                    async for mysql_db in mysql_db_provider():
                        # Build query to fetch products by IDs
                        placeholders = ",".join([f":id_{i}" for i in range(len(product_ids))])
                        query = f"""
                            SELECT 
                                c.id, c.name, c.price, c.color, c.url,
                                ci.image_url_small, cat.name as category
                            FROM catalog c
                            LEFT JOIN catalog_image ci ON c.id = ci.catalog_id AND ci.is_main = 1
                            LEFT JOIN category cat ON c.category_id = cat.id
                            WHERE c.id IN ({placeholders})
                            AND c.stock > 0
                        """
                        params = {f"id_{i}": int(pid) for i, pid in enumerate(product_ids)}
                        
                        result = await mysql_db.execute(text(query), params)
                        rows = result.mappings().all()
                        
                        # Create a map of fetched products
                        fetched_products = {str(row["id"]): row for row in rows}
                        
                        # Create ProductCard objects preserving order from search results
                        for product_id in product_ids:
                            if product_id in fetched_products:
                                row = fetched_products[product_id]
                                payload = product_data_map.get(product_id, {})
                                
                                product_cards.append(
                                    ProductCard(
                                        id=product_id,
                                        name=row.get("name") or payload.get("product_name", ""),
                                        image_url=self._image_url_handler(row.get("image_url_small")),
                                        price=float(row.get("price", 0.0)),
                                        color=row.get("color") or payload.get("color"),
                                        product_url=self._product_url_handler(row.get("url")),
                                        category=row.get("category") or payload.get("category_name"),
                                    )
                                )
                        break
                except Exception as e:
                    logger.warning(f"Failed to fetch product data from MySQL: {e}, using payload data only")
                    # Fallback to payload data only
                    product_cards = self._convert_to_product_cards(results)
            else:
                # Use payload data only
                product_cards = self._convert_to_product_cards(results)

            logger.info(
                f"Vector search found {len(product_cards)} products",
                extra={
                    "query": user_query,
                    "search_time": search_time,
                    "avg_vector_score": avg_vector_score,
                    "avg_bm25_score": avg_bm25_score,
                },
            )

            return product_cards, search_time, avg_vector_score, avg_bm25_score

        except Exception as e:
            logger.exception(
                f"Vector search failed: {e}",
                extra={"query_params": query_params},
            )
            return [], None, None, None


# Singleton instance
vector_product_service = VectorProductService()

