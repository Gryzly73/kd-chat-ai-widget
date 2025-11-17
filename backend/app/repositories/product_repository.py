"""
Repository interface and MySQL implementation for product queries.

This module provides a small abstraction over direct DB execution so
that `ProductService` can depend on an interface instead of composing
SQL and talking to the DB directly.
"""

from typing import Any, Dict, List

from app.core.logging import get_logger
from app.services.product_sql_query import ProductSQLQueryBuilder
from app.services.search_strategies import (
    FullTextRelaxed,
    FullTextStrict,
    PartialMatchSearch,
)
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = get_logger(__name__)


class IProductRepository:
    """Repository interface for product queries."""

    async def find_products(
        self,
        db: AsyncSession,
        query_params: Dict[str, Any],
        relaxed_on_empty: bool = False,
    ) -> List[Dict[str, Any]]:
        """Find products by params and return raw DB rows (mappings).

        Implementations must return a list of mapping-like dicts where
        keys match those produced by the SQL builder.
        """
        raise NotImplementedError


class MySQLProductRepository(IProductRepository):
    """MySQL implementation that embeds SQL builder + execution logic."""

    async def find_products(
        self,
        db: AsyncSession,
        query_params: Dict[str, Any],
        relaxed_on_empty: bool = False,
    ) -> List[Dict[str, Any]]:
        keywords = query_params.get("keywords")

        # If no keywords provided, run a simple base query
        if not keywords:
            builder = ProductSQLQueryBuilder()
            builder.build_base()
            builder.add_stock_and_image_filters()
            builder.add_price_filters(query_params)
            builder.add_limit(query_params)
            sql_query = builder.to_query()
            logger.info(
                f"Executing MySQL query: {sql_query} with params {builder.params}"
            )
            result = await db.execute(text(sql_query), builder.params)
            return result.mappings().all()

        # Compose strategies; order matters. The PartialMatchSearch is kept
        # last and serves as the LIKE-based fallback.
        strategies = [FullTextStrict()]
        if relaxed_on_empty:
            strategies.append(FullTextRelaxed())
        strategies.append(PartialMatchSearch())

        rows: List[Dict[str, Any]] = []
        for strat in strategies:
            try:
                strat_rows = await strat.search(db, query_params)
                if strat_rows:
                    rows = strat_rows
                    break
            except Exception as e:
                logger.warning(
                    f"Search strategy {strat.__class__.__name__} failed",
                    error=str(e),
                    query_params=query_params,
                )
                # try next strategy
                continue

        return rows


# Singleton instance for quick use; code that needs DI can instantiate its own.
product_repository = MySQLProductRepository()
