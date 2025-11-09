"""
Core модули проекта
"""

from .universal_embedding_service import UniversalEmbeddingService, EmbeddingMethod
from .product_text_structure import (
    structure_product_text_basic,
    structure_product_text_extended,
    structure_product_text_comprehensive,
    structure_product_text_context,
    structure_product_text
)

__all__ = [
    'UniversalEmbeddingService',
    'EmbeddingMethod',
    'structure_product_text_basic',
    'structure_product_text_extended',
    'structure_product_text_comprehensive',
    'structure_product_text_context',
    'structure_product_text',
]

