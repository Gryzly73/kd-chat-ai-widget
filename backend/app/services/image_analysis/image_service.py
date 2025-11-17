"""
Image analysis service using VLM models.
"""

import asyncio
import base64
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.core.logging import get_logger
from app.services.ai_parser import extract_json_from_text
from app.services.image_analysis.image_resizer import ImageResizer
from app.services.image_analysis.vlm_provider import (
    ProviderResponse,
    get_vlm_provider,
)
from app.services.prompts.prompts import get_prompts
from app.services.utils.tmpfile_manager import ITempFileManager
from app.services.utils.tmpfile_manager import (
    temp_file_manager as default_temp_file_manager,
)

logger = get_logger(__name__)


@dataclass
class ImageProductCandidate:
    """Structured product candidate extracted from an image."""

    name: str
    color: Optional[str] = None
    synonyms: List[str] = field(default_factory=list)
    confidence: Optional[float] = None


@dataclass
class ImageCandidatesResult:
    """Result payload for candidate extraction including fallback keywords."""

    candidates: List[ImageProductCandidate] = field(default_factory=list)
    keywords: Optional[str] = None


class ImageService:
    """Service for analyzing images using VLM models."""

    def __init__(
        self,
        image_resizer: Optional[ImageResizer] = None,
        temp_file_manager: Optional[ITempFileManager] = None,
    ):
        """Initialize image service.

        The image_resizer is injected to follow dependency inversion and allow
        easy testing and replacement of the resizing strategy.
        """
        # NOTE: provider client and model are delegated to `vlm_provider`.
        # This keeps the service decoupled from concrete provider implementations.
        self.default_provider_name = settings.ai.provider or "yandex"
        # Dependency: image resizer used before base64 encoding
        self.image_resizer = image_resizer or ImageResizer()
        # Dependency: temporary file manager
        self.temp_file_manager = temp_file_manager or default_temp_file_manager

    def _load_image_as_base64(self, image_path: str) -> str:
        """Load image and return base64-encoded string. Resize before encoding if possible."""
        with open(image_path, "rb") as f:
            data = f.read()

        # Try to resize image if resizer is available. On any failure, fall
        # back to original bytes to avoid breaking the analysis flow.
        try:
            if getattr(self, "image_resizer", None):
                data = self.image_resizer.resize_image_bytes(data)
        except Exception:
            logger.exception("Image resizing failed, using original bytes")

        return base64.b64encode(data).decode("utf-8")

    async def analyze_image(
        self, image_path: str, prompt: str, session_id: Optional[str] = None
    ) -> str:
        """Analyze image using VLM model.

        Args:
            image_path: Path to the image file
            prompt: Analysis prompt in Russian
            session_id: Optional session ID for context

        Returns:
            AI-generated image description
        """
        try:
            # Load image as base64
            image_b64 = self._load_image_as_base64(image_path)

            # Build multimodal message for VLM
            messages = [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_b64}"
                            },
                        },
                    ],
                }
            ]

            # Resolve provider and delegate the multimodal request
            provider_name = (
                getattr(settings.ai, "provider", None)
                or self.default_provider_name
            )
            logger.debug("Selected VLM provider: %s", provider_name)
            provider = await get_vlm_provider(provider_name)
            response: ProviderResponse = await provider.create_completion(
                messages=messages, temperature=0.5, max_tokens=2000
            )
            logger.debug(
                "VLM response received (len content=%s) provider=%s",
                len(response.content) if response.content else 0,
                provider_name,
            )
            try:
                logger.debug(
                    "VLM analysis response content: %s",
                    (response.content or "").strip(),
                )
            except Exception:
                logger.debug("VLM analysis response content: <unserializable>")

            return (
                response.content or "Не удалось проанализировать изображение."
            )

        except Exception as e:
            logger.error(f"Image analysis failed: {str(e)}")
            return f"Ошибка при анализе изображения: {str(e)}"

    async def process_uploaded_image(
        self,
        image_data: bytes,
        filename: str,
        prompt: str,
        session_id: Optional[str] = None,
    ) -> str:
        """Process uploaded image data.

        Args:
            image_data: Raw image bytes
            filename: Original filename
            prompt: Analysis prompt
            session_id: Optional session ID

        Returns:
            AI-generated image description
        """
        try:
            # Create temporary file for image using manager
            suffix = Path(filename).suffix.lower() if filename else ".jpg"
            if suffix not in [
                ".jpg",
                ".jpeg",
                ".png",
                ".gif",
                ".bmp",
                ".webp",
            ]:
                suffix = ".jpg"

            async with self.temp_file_manager.create(
                suffix=suffix
            ) as tmp_path:
                # Write bytes off the event loop to avoid blocking
                await asyncio.to_thread(tmp_path.write_bytes, image_data)

                logger.info(
                    f"Processing image analysis for file: {filename}, "
                    f"size: {len(image_data)} bytes"
                )

                # Analyze image
                description = await self.analyze_image(
                    str(tmp_path), prompt, session_id
                )

                logger.info(
                    f"Image analysis completed, description length: {len(description)}"
                )

                return description

        except Exception as e:
            logger.error(f"Error processing uploaded image: {str(e)}")
            raise

    async def extract_product_info_from_image(
        self, image_path: str, session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Extract structured product information from image for search.

        Args:
            image_path: Path to the image file
            session_id: Optional session ID for context

        Returns:
            Dictionary with query parameters for ProductService.search_products
        """
        try:
            # Load structured prompt for product information extraction from prompts YAML
            prompts = await get_prompts()
            prompt = prompts.image_product_prompt.content

            # Load image as base64
            image_b64 = self._load_image_as_base64(image_path)

            # Build multimodal message for VLM
            messages = [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_b64}"
                            },
                        },
                    ],
                }
            ]

            # Get VLM provider and make request
            provider_name = (
                getattr(settings.ai, "provider", None)
                or self.default_provider_name
            )
            logger.debug(
                "Using VLM provider for product extraction: %s", provider_name
            )
            provider = await get_vlm_provider(provider_name)

            response: ProviderResponse = await provider.create_completion(
                messages=messages, temperature=0.3, max_tokens=2000
            )

            logger.debug(
                "VLM product extraction response received (len content=%s)",
                len(response.content) if response.content else 0,
            )
            # Log full model response for debugging (content and structured_data)
            try:
                logger.debug(
                    "VLM response content: %s",
                    (response.content or "").strip(),
                )
            except Exception:
                logger.debug("VLM response content: <unserializable>")
            try:
                logger.debug(
                    "VLM response structured_data: %s",
                    getattr(response, "structured_data", None),
                )
            except Exception:
                logger.debug("VLM response structured_data: <unserializable>")

            # Extract structured data from response (parse JSON from content/raw)
            product_info: Dict[str, Any] = {}
            raw_content = ""
            try:
                raw_content = response.content or ""
            except Exception:
                try:
                    raw_content = getattr(response, "raw", "") or ""
                except Exception:
                    raw_content = ""

            if raw_content:
                try:
                    product_info = json.loads(raw_content)
                except json.JSONDecodeError:
                    json_block = extract_json_from_text(raw_content)
                    if json_block:
                        try:
                            product_info = json.loads(json_block)
                        except json.JSONDecodeError:
                            product_info = {}

            if not product_info:
                logger.warning(
                    "No structured data extracted from VLM response"
                )
                return {}

            # Convert to query parameters for ProductService
            query_params = self._convert_to_query_params(product_info)

            logger.info(f"Extracted product info from image: {query_params}")

            return query_params

        except Exception as e:
            logger.error(f"Product info extraction failed: {str(e)}")
            return {}

    async def extract_product_candidates_from_image(
        self, image_path: str, session_id: Optional[str] = None
    ) -> ImageCandidatesResult:
        """Extract ranked product candidates and fallback keywords from image."""
        result = ImageCandidatesResult()
        candidates = result.candidates

        try:
            prompts = await get_prompts()
            prompt = prompts.image_product_candidates_prompt.content

            image_b64 = self._load_image_as_base64(image_path)
            messages = [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_b64}"
                            },
                        },
                    ],
                }
            ]

            provider_name = (
                getattr(settings.ai, "provider", None)
                or self.default_provider_name
            )
            logger.debug(
                "Using VLM provider for product candidates: %s", provider_name
            )
            provider = await get_vlm_provider(provider_name)

            response: ProviderResponse = await provider.create_completion(
                messages=messages, temperature=0.2, max_tokens=2000
            )

            raw_content = ""
            try:
                raw_content = response.content or ""
            except Exception:
                raw_content = getattr(response, "raw", "") or ""

            if not raw_content:
                logger.warning("Empty VLM response for product candidates")
                return result

            try:
                logger.debug(
                    "VLM candidate response content: %s", raw_content.strip()
                )
            except Exception:
                logger.debug(
                    "VLM candidate response content: <unserializable>"
                )

            payload: Dict[str, Any] = {}
            try:
                payload = json.loads(raw_content)
            except json.JSONDecodeError:
                json_block = extract_json_from_text(raw_content)
                if json_block:
                    try:
                        payload = json.loads(json_block)
                    except json.JSONDecodeError:
                        logger.warning(
                            "Failed to parse JSON for product candidates"
                        )
                        payload = {}

            if isinstance(payload, dict):
                raw_keywords = payload.get("keywords")
                if isinstance(raw_keywords, str):
                    result.keywords = raw_keywords.strip() or None

            items = payload.get("items") if isinstance(payload, dict) else None
            if not items or not isinstance(items, list):
                logger.warning(
                    "No candidates extracted from VLM response for image"
                )
                return result

            max_items = max(0, settings.ai.image_product_max_candidates)
            for item in items:
                if max_items and len(candidates) >= max_items:
                    break
                if not isinstance(item, dict):
                    continue

                name = str(item.get("name", "")).strip()
                if not name:
                    continue

                color_value = item.get("color")
                color = (
                    str(color_value).strip()
                    if isinstance(color_value, str)
                    else None
                )
                color = color or None

                raw_synonyms = item.get("synonyms", [])
                synonyms: List[str] = []
                if isinstance(raw_synonyms, list):
                    for synonym in raw_synonyms:
                        if isinstance(synonym, str):
                            cleaned = synonym.strip()
                            if cleaned and cleaned.lower() != name.lower():
                                synonyms.append(cleaned)

                confidence_value = item.get("confidence")
                confidence = (
                    float(confidence_value)
                    if isinstance(confidence_value, (int, float))
                    else None
                )

                candidates.append(
                    ImageProductCandidate(
                        name=name,
                        color=color,
                        synonyms=synonyms,
                        confidence=confidence,
                    )
                )

            logger.info(
                "Extracted %s product candidates from image", len(candidates)
            )

            return result
        except Exception as e:
            logger.error(f"Product candidate extraction failed: {str(e)}")
            return result

    def _convert_to_query_params(
        self, product_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Convert extracted product info to ProductService query parameters.

        Args:
            product_info: Structured data from VLM

        Returns:
            Query parameters dict for ProductService.search_products
        """
        query_params = {}

        # Build keywords from various fields
        keywords_parts = []

        # Add main keywords
        if keywords := product_info.get("keywords"):
            if isinstance(keywords, str):
                keywords_parts.append(keywords)
            elif isinstance(keywords, list):
                keywords_parts.extend(keywords)

        # Add categories
        if categories := product_info.get("categories"):
            if isinstance(categories, list):
                keywords_parts.extend(categories)
            elif isinstance(categories, str):
                keywords_parts.append(categories)

        # Add materials
        if materials := product_info.get("materials"):
            if isinstance(materials, list):
                keywords_parts.extend(materials)
            elif isinstance(materials, str):
                keywords_parts.append(materials)

        # Add style
        if style := product_info.get("style"):
            keywords_parts.append(style)

        # Add room type
        if room_type := product_info.get("room_type"):
            keywords_parts.append(room_type)

        # Combine all keywords
        if keywords_parts:
            query_params["keywords"] = " ".join(keywords_parts)

        # Add colors as separate field for potential filtering
        if colors := product_info.get("colors"):
            if isinstance(colors, list) and colors:
                # For now, just add to keywords, but could be used for color filtering
                query_params["keywords"] = (
                    f"{query_params.get('keywords', '')} {' '.join(colors)}".strip()
                )

        # Set reasonable defaults for search
        # query_params["limit"] = 20  # Limit results
        query_params["limit"] = 1000  # Limit results

        logger.debug(f"Converted product info to query params: {query_params}")

        return query_params


# Singleton instance
image_service = ImageService(temp_file_manager=default_temp_file_manager)
