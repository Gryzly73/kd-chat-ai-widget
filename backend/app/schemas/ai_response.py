from typing import Any, Dict, List

from pydantic import BaseModel, Field

from app.schemas.chat import ProductCard


class AIProductsQuery(BaseModel):
    """Pydantic model for products_query returned by AI"""

    price_min: float | None = Field(default=None)
    price_max: float | None = Field(default=None)
    keywords: str | None = Field(default=None)
    item_name: str | None = Field(default=None)
    category: str | None = Field(default=None)
    limit: int | None = Field(default=None)


class AIResponse(BaseModel):
    """Pydantic model for the AI response object"""

    text: str
    products_query: AIProductsQuery | None = Field(default=None)
    navigation: Dict[str, str | None] | None = Field(default=None)
    product_cards: List[ProductCard] | None = Field(default=None)
    search_time: float | None = Field(default=None, description="Product search time in seconds")
    vector_score: float | None = Field(default=None, description="Average vector search score")
    bm25_score: float | None = Field(default=None, description="Average BM25 search score")

    class Config:
        orm_mode = True


class ClassifierResponse(BaseModel):
    """Pydantic model for classification result of a user query"""

    intent: str
    slots: Dict[str, Any] | None = None
    confidence: float | None = None
    raw: Dict[str, Any] | None = None

    class Config:
        orm_mode = True
