"""
Service for searching products in MySQL database - SQL builder only
"""

from typing import Any, Dict, List, Optional

from app.services.utils.keywords import prepare_keywords


class ProductSQLQueryBuilder:
    """Builder for product search SQL and parameters."""

    def __init__(self) -> None:
        self.sql_parts: List[str] = []
        self.params: Dict[str, Any] = {}

    def build_base(self) -> None:
        self.sql_parts = [
            "SELECT c.id, c.name, c.url, c.short, c.price, ctg.name AS category, "
            "gal_first.image_small AS image_url_small, COALESCE(prop_item.name, prop_color.value) AS color "
            "FROM catalog c "
            "LEFT JOIN category ctg ON c.category_id = ctg.id "
            "LEFT JOIN (SELECT ids, SUBSTRING_INDEX(GROUP_CONCAT(gal.image_small ORDER BY gal.id ASC SEPARATOR '||'), '||', 1) AS image_small "
            "FROM gallery gal WHERE gal.show = 1 GROUP BY ids) gal_first ON gal_first.ids = c.id "
            "LEFT JOIN catalog_property_value prop_color ON prop_color.catalog_id = c.id AND prop_color.property_id = 4 "
            "LEFT JOIN catalog_property_item prop_item ON prop_item.id = prop_color.value_id "
            "WHERE 1=1",
        ]

    def add_stock_and_image_filters(self) -> None:
        self.sql_parts.append(
            "AND (c.stock > 0 OR c.stock_shops > 0 OR c.other > 0)"
        )
        self.sql_parts.append(
            "AND gal_first.image_small IS NOT NULL AND gal_first.image_small <> ''"
        )

    def add_price_filters(self, query_params: Dict[str, Any]) -> None:
        if price_min := query_params.get("price_min"):
            self.sql_parts.append("AND c.price >= :price_min")
            self.params["price_min"] = price_min
        if price_max := query_params.get("price_max"):
            self.sql_parts.append("AND c.price <= :price_max")
            self.params["price_max"] = price_max

    def add_keywords_filter(self, keywords: Optional[str]) -> Optional[int]:
        # Prepare keywords for fulltext boolean search; if preparation
        # yields nothing, skip adding the fulltext clause.
        ft_keywords = prepare_keywords(keywords)
        if not ft_keywords:
            return None

        self.sql_parts.append(
            "AND MATCH(c.name, c.short) AGAINST(:ft_keywords IN BOOLEAN MODE)"
        )
        self.params["ft_keywords"] = ft_keywords
        return len(self.sql_parts) - 1

    def add_limit(self, query_params: Dict[str, Any]) -> None:
        if limit := query_params.get("limit"):
            try:
                limit_int = int(limit)
                self.sql_parts.append(f"LIMIT {limit_int}")
            except Exception:
                pass

    def to_query(self) -> str:
        return " ".join(self.sql_parts)
