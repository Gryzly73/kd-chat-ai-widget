from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Protocol, Set

from app.core.config import settings
from app.core.logging import get_logger
from app.database.mysql_connection import get_mysql_db
from app.schemas.chat import ProductCard
from app.services.ai_service import ai_service as default_ai_service
from app.services.ai_worker import AIRequestHandler
from app.services.image_analysis.image_service import (
    ImageCandidatesResult,
    ImageProductCandidate,
    ImageService,
    image_service,
)
from app.services.product_service import ProductMapper, product_service
from app.services.prompts.prompts import get_prompts
from app.services.search_strategies import FullTextStrict
from app.services.utils.keywords import (
    filter_products_by_color,
    filter_products_by_item_name,
)
from app.services.utils.tmpfile_manager import ITempFileManager
from app.services.utils.tmpfile_manager import (
    temp_file_manager as default_temp_file_manager,
)

logger = get_logger(__name__)


async def _suggest_sections_for_keywords(
    keywords: str,
    session_id: Optional[str],
) -> Optional[Dict[str, Any]]:
    if not keywords:
        return None
    try:
        prompts = await get_prompts()
        handler = AIRequestHandler(
            ai_service=default_ai_service,
            product_service=product_service,
            prompts=prompts,
            messages_for_ai=[{"role": "user", "content": keywords}],
            session_id=session_id,
        )
        return await handler.suggest_sections_for_query(
            {"keywords": keywords}, get_mysql_db
        )
    except Exception as exc:
        logger.warning(
            "Suggest sections fallback failed",
            error=str(exc),
            keywords=keywords,
        )
        return None


@dataclass
class ImageProductSearchResult:
    """Normalized result of image-based product search."""

    message: str
    product_cards: List[ProductCard] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class ImageProductSearchStrategy(Protocol):
    """Strategy contract for image-based product search."""

    async def search(
        self, image_data: bytes, filename: str, session_id: Optional[str]
    ) -> ImageProductSearchResult: ...


class KeywordsImageProductSearchStrategy(ImageProductSearchStrategy):
    """Existing keyword-based image search strategy."""

    def __init__(
        self,
        image_service: ImageService,
        temp_manager: ITempFileManager = default_temp_file_manager,
    ) -> None:
        self.image_service = image_service
        self.temp_manager = temp_manager

    async def search(
        self, image_data: bytes, filename: str, session_id: Optional[str]
    ) -> ImageProductSearchResult:
        suffix = (filename and f".{filename.split('.')[-1]}".lower()) or ".jpg"
        if suffix not in {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}:
            suffix = ".jpg"

        query_params: Dict[str, Any] = {}
        async with self.temp_manager.create(suffix=suffix) as tmp_path:
            await asyncio.to_thread(tmp_path.write_bytes, image_data)
            query_params = (
                await self.image_service.extract_product_info_from_image(
                    image_path=str(tmp_path), session_id=session_id
                )
            )

        if not query_params or not query_params.get("keywords"):
            message = "На изображении не найдены товары для поиска в каталоге мебели и предметов интерьера."
            return ImageProductSearchResult(
                message=message,
                product_cards=[],
                metadata={
                    "strategy": "keywords",
                    "query_params": query_params,
                },
            )

        product_cards: List[ProductCard] = []
        async for search_db in get_mysql_db():
            product_cards = await product_service.search_products(
                db=search_db,
                query_params=query_params,
                relaxed_on_empty=True,
            )
            break

        if product_cards:
            message = f"Товары, которые могут подойти:"
        else:
            message = "По вашему изображению не найдено подходящих товаров."

        min_results = settings.ai.image_product_min_results
        metadata = {
            "strategy": "keywords",
            "query_params": query_params,
            "products_found": len(product_cards),
            "threshold": min_results,
        }

        if len(product_cards) < min_results:
            fallback_keywords = self._resolve_fallback_keywords(query_params)
            suggestion = await _suggest_sections_for_keywords(
                fallback_keywords, session_id
            )
            if suggestion:
                metadata["fallback_triggered"] = True
                metadata["fallback"] = {
                    "type": "suggest_sections_for_query",
                    "keywords": fallback_keywords,
                    "navigation": suggestion.get("navigation"),
                }
                return ImageProductSearchResult(
                    message=suggestion.get("text")
                    or "К сожалению, подходящих товаров не найдено.",
                    product_cards=[],
                    metadata=metadata,
                )
            metadata["fallback_triggered"] = True
        else:
            metadata["fallback_triggered"] = False

        return ImageProductSearchResult(
            message=message,
            product_cards=product_cards,
            metadata=metadata,
        )

    def _resolve_fallback_keywords(self, query_params: Dict[str, Any]) -> str:
        keywords = query_params.get("keywords")
        if isinstance(keywords, str):
            return keywords
        if isinstance(keywords, list):
            return ", ".join([str(k) for k in keywords if str(k).strip()])[
                :200
            ]
        return ""


class CandidateImageProductSearchStrategy(ImageProductSearchStrategy):
    """Candidate-based image search strategy using VLM-ranked items."""

    def __init__(
        self,
        image_service: ImageService,
        temp_manager: ITempFileManager = default_temp_file_manager,
        max_synonyms: int = 2,
        search_limit: int = 50,
    ) -> None:
        self.image_service = image_service
        self.temp_manager = temp_manager
        self.max_synonyms = max(0, max_synonyms)
        self.search_limit = max(1, search_limit)
        self._strict_strategy = FullTextStrict()

    async def search(
        self, image_data: bytes, filename: str, session_id: Optional[str]
    ) -> ImageProductSearchResult:
        suffix = (filename and f".{filename.split('.')[-1]}".lower()) or ".jpg"
        if suffix not in {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}:
            suffix = ".jpg"

        async with self.temp_manager.create(suffix=suffix) as tmp_path:
            await asyncio.to_thread(tmp_path.write_bytes, image_data)
            candidates_result = (
                await self.image_service.extract_product_candidates_from_image(
                    image_path=str(tmp_path), session_id=session_id
                )
            )
            candidates = candidates_result.candidates
            extracted_keywords = candidates_result.keywords

        if not candidates:
            message = "Не удалось определить конкретные товары по изображению."
            return ImageProductSearchResult(
                message=message,
                product_cards=[],
                metadata={
                    "strategy": "candidates",
                    "candidates": [],
                    "extracted_keywords": extracted_keywords,
                },
            )

        seen_products: Set[str] = set()
        product_cards: List[ProductCard] = []
        candidate_metadata: List[Dict[str, Any]] = []

        async for search_db in get_mysql_db():
            for candidate in candidates:
                attempts = self._build_attempts(candidate)
                candidate_result_ids: List[str] = []

                for attempt_idx, attempt in enumerate(attempts):
                    query_params = {
                        "keywords": attempt,
                        "item_name": attempt,
                        "color": candidate.color,
                        "limit": self.search_limit,
                    }
                    try:
                        rows = await self._strict_strategy.search(
                            search_db, query_params
                        )
                    except Exception as exc:
                        logger.warning(
                            "Strict search failed for attempt",
                            error=str(exc),
                            attempt=attempt,
                            candidate=candidate.name,
                        )
                        continue

                    if candidate.color:
                        rows = await filter_products_by_color(
                            rows, candidate.color
                        )
                    rows = await filter_products_by_item_name(rows, attempt)

                    if not rows:
                        continue

                    mapped_cards = [ProductMapper.map_row(row) for row in rows]
                    for card in mapped_cards:
                        if card.id in seen_products:
                            continue
                        seen_products.add(card.id)
                        product_cards.append(card)
                        candidate_result_ids.append(card.id)

                    # stop trying synonyms if products found
                    if candidate_result_ids:
                        break

                candidate_metadata.append(
                    {
                        "name": candidate.name,
                        "color": candidate.color,
                        "confidence": candidate.confidence,
                        "attempts": attempts,
                        "matched_product_ids": candidate_result_ids,
                    }
                )

            break

        fallback_triggered = (
            len(product_cards) < settings.ai.image_product_min_results
        )
        metadata: Dict[str, Any] = {
            "strategy": "candidates",
            "candidates": candidate_metadata,
            "products_found": len(product_cards),
            "threshold": settings.ai.image_product_min_results,
            "fallback_triggered": fallback_triggered,
            "extracted_keywords": extracted_keywords,
        }

        if not fallback_triggered:
            message = (
                "Товары, которые могут подойти:"
                if product_cards
                else "Подходящих товаров в каталоге найти не удалось."
            )
            return ImageProductSearchResult(
                message=message,
                product_cards=product_cards,
                metadata=metadata,
            )

        fallback_keywords = self._resolve_fallback_keywords(
            extracted_keywords, candidates
        )
        if fallback_keywords:
            suggestion = await _suggest_sections_for_keywords(
                fallback_keywords, session_id
            )
            if suggestion:
                metadata["fallback"] = {
                    "type": "suggest_sections_for_query",
                    "keywords": fallback_keywords,
                    "navigation": suggestion.get("navigation"),
                }
                message = suggestion.get("text") or (
                    "К сожалению, подходящих товаров не найдено."
                )
                return ImageProductSearchResult(
                    message=message,
                    product_cards=[],
                    metadata=metadata,
                )

        message = (
            "Товары, которые могут подойти:"
            if product_cards
            else "Подходящих товаров в каталоге найти не удалось."
        )
        return ImageProductSearchResult(
            message=message,
            product_cards=product_cards,
            metadata=metadata,
        )

    def _build_attempts(self, candidate: ImageProductCandidate) -> List[str]:
        base_name = candidate.name.strip()
        attempts: List[str] = []
        if base_name:
            attempts.append(base_name)

        if candidate.synonyms:
            for synonym in candidate.synonyms[: self.max_synonyms]:
                cleaned = synonym.strip()
                if cleaned and cleaned not in attempts:
                    attempts.append(cleaned)

        return attempts

    def _resolve_fallback_keywords(
        self,
        extracted_keywords: Optional[str],
        candidates: List[ImageProductCandidate],
    ) -> Optional[str]:
        if extracted_keywords:
            return extracted_keywords

        candidate_names = [
            c.name.strip() for c in candidates if c.name.strip()
        ]
        if candidate_names:
            return ", ".join(candidate_names[:5])

        return None


class ImageProductSearchService:
    """Coordinator that selects appropriate search strategy."""

    def __init__(
        self,
        strategies: Dict[str, ImageProductSearchStrategy],
        default_strategy: str = "keywords",
    ) -> None:
        self._strategies = strategies
        self._default_strategy = default_strategy

    def _resolve_strategy(self) -> ImageProductSearchStrategy:
        mode = (
            getattr(settings.ai, "image_product_search_mode", None) or ""
        ).lower()
        strategy = self._strategies.get(mode)
        if not strategy:
            logger.warning(
                "Unknown image product search mode '%s', falling back to '%s'",
                mode,
                self._default_strategy,
            )
            strategy = self._strategies[self._default_strategy]
        return strategy

    async def search_products(
        self, image_data: bytes, filename: str, session_id: Optional[str]
    ) -> ImageProductSearchResult:
        strategy = self._resolve_strategy()
        return await strategy.search(image_data, filename, session_id)


image_product_search_service = ImageProductSearchService(
    strategies={
        "keywords": KeywordsImageProductSearchStrategy(image_service),
        "candidates": CandidateImageProductSearchStrategy(
            image_service,
            max_synonyms=settings.ai.image_product_max_synonyms,
            search_limit=settings.ai.image_product_search_limit,
        ),
    },
    default_strategy="keywords",
)
