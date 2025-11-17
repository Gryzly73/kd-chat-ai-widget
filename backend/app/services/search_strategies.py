"""
SearchStrategy interface and implementations for product search.

Implements three strategies:
- FullTextStrict: uses boolean fulltext MATCH ... AGAINST with prepared keywords
- FullTextRelaxed: uses relaxed fulltext keywords (terms optional)
- PartialMatchSearch: uses LIKE-based matching (used as a fallback)

Each strategy is responsible for building its own SQL via
`ProductSQLQueryBuilder` and executing the query.
"""

from typing import Any, Dict, List, Optional

from app.core.logging import get_logger
from app.services.product_sql_query import ProductSQLQueryBuilder
from app.services.utils.keywords import (
    prepare_keywords,
    prepare_keywords_relaxed,
)
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = get_logger(__name__)


class SearchStrategy:
    """Base class for search strategies."""

    async def search(
        self, db: AsyncSession, query_params: Dict[str, Any]
    ) -> Optional[List[Dict[str, Any]]]:
        raise NotImplementedError


class FullTextStrict(SearchStrategy):
    """Fulltext search with strict keywords."""

    async def search(self, db: AsyncSession, query_params: Dict[str, Any]):
        keywords = query_params.get("keywords")
        if not keywords:
            return None

        ft_keywords = await prepare_keywords(keywords)

        builder = ProductSQLQueryBuilder()
        builder.build_base()
        builder.add_stock_and_image_filters()
        builder.add_price_filters(query_params)

        clause_index = builder.add_keywords_filter(ft_keywords)
        if clause_index is None:
            return None

        builder.add_limit(query_params)

        sql_query = builder.to_query()
        logger.info(
            f"Executing FT strict query: {sql_query} with params {builder.params}"
        )
        result = await db.execute(text(sql_query), builder.params)
        return result.mappings().all()


class FullTextRelaxed(SearchStrategy):
    """Fulltext search with relaxed keywords."""

    async def search(self, db: AsyncSession, query_params: Dict[str, Any]):
        keywords = query_params.get("keywords")
        if not keywords:
            return None

        # Prepare relaxed fulltext; if nothing produced, skip
        relaxed_ft = await prepare_keywords_relaxed(keywords)
        if not relaxed_ft:
            return None

        ft_keywords = await prepare_keywords(keywords)

        builder = ProductSQLQueryBuilder()
        builder.build_base()
        builder.add_stock_and_image_filters()
        builder.add_price_filters(query_params)

        clause_index = builder.add_keywords_filter(ft_keywords)
        if clause_index is None:
            return None

        # override prepared ft keywords with relaxed version
        builder.params["ft_keywords"] = relaxed_ft
        builder.add_limit(query_params)

        sql_query = builder.to_query()
        logger.info(
            f"Executing FT relaxed query: {sql_query} with params {builder.params}"
        )
        result = await db.execute(text(sql_query), builder.params)
        return result.mappings().all()


class PartialMatchSearch(SearchStrategy):
    """LIKE-based search used as a fallback when fulltext is not available
    or fails.
    """

    async def search(self, db: AsyncSession, query_params: Dict[str, Any]):
        keywords = query_params.get("keywords")
        if not keywords:
            return None

        ft_keywords = await prepare_keywords(keywords)

        builder = ProductSQLQueryBuilder()
        builder.build_base()
        builder.add_stock_and_image_filters()
        builder.add_price_filters(query_params)

        # Replace fulltext clause with LIKE clause
        clause_index = builder.add_keywords_filter(ft_keywords)
        if clause_index is None:
            # if add_keywords_filter didn't produce a clause, still attempt
            # a LIKE-based append
            builder.sql_parts.append(
                "AND (c.name LIKE :keywords OR c.short LIKE :keywords)"
            )
        else:
            builder.sql_parts[clause_index] = (
                "AND (c.name LIKE :keywords OR c.short LIKE :keywords)"
            )

        if "ft_keywords" in builder.params:
            builder.params.pop("ft_keywords")
        builder.params["keywords"] = f"%{keywords}%"
        builder.add_limit(query_params)

        sql_query = builder.to_query()
        logger.info(
            f"Executing partial match (LIKE) query: {sql_query} with params {builder.params}"
        )
        result = await db.execute(text(sql_query), builder.params)
        return result.mappings().all()
