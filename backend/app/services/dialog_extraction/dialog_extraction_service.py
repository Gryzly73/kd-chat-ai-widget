"""Dialog extraction service for accumulating product characteristics in conversation context."""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from pathlib import Path
import sys

from app.core.logging import get_logger
from app.schemas.chat import ProductCard

from .dialog_context import DialogContext

logger = get_logger(__name__)

# Временно импортируем классы из scripts (потом перенесем в backend)
try:
    # Добавляем путь к scripts для импорта
    project_root = Path(__file__).resolve().parent.parent.parent.parent
    scripts_path = project_root / "scripts" / "prompts" / "extraction"
    if str(scripts_path) not in sys.path:
        sys.path.insert(0, str(scripts_path.parent.parent.parent))

    from scripts.prompts.extraction.test_dialog_extraction import (
        DialogTester,
        QueryClassifier,
        ContextualIntentAnalyzer,
        CharacteristicsExtractor,
        ClarificationQuestionGenerator,
        CharacteristicsConfirmationGenerator,
        ClarificationAnalyzer,
    )
except ImportError as e:
    logger.error(f"Failed to import dialog extraction classes: {e}")
    DialogTester = None


class DialogExtractionService:
    """Сервис для диалогового извлечения характеристик товаров"""

    def __init__(self):
        self._contexts: Dict[str, DialogContext] = {}  # Хранение контекста в памяти
        self._dialog_testers: Dict[str, DialogTester] = {}  # Кэш DialogTester для каждой сессии
        self._cleanup_task: Optional[asyncio.Task] = None
        self._cleanup_interval = 300  # 5 минут в секундах
        self._context_timeout = 300  # 5 минут таймаут для контекста

        # Запускаем периодическую очистку
        self._start_cleanup_task()

    def _start_cleanup_task(self):
        """Запустить фоновую задачу для очистки истекших контекстов"""
        if self._cleanup_task is None or self._cleanup_task.done():
            self._cleanup_task = asyncio.create_task(self._cleanup_expired_contexts_loop())

    async def _cleanup_expired_contexts_loop(self):
        """Цикл периодической очистки истекших контекстов (каждые 5 минут)"""
        while True:
            try:
                await asyncio.sleep(self._cleanup_interval)
                await self.cleanup_expired_contexts()
            except asyncio.CancelledError:
                logger.info("Cleanup task cancelled")
                break
            except Exception as e:
                logger.error(f"Error in cleanup loop: {e}")

    async def cleanup_expired_contexts(self):
        """Очистить истекшие контексты"""
        expired_sessions = []
        for session_id, context in self._contexts.items():
            if context.is_expired(timeout_minutes=self._context_timeout // 60):
                expired_sessions.append(session_id)

        for session_id in expired_sessions:
            del self._contexts[session_id]
            if session_id in self._dialog_testers:
                del self._dialog_testers[session_id]
            logger.info(f"Контекст сессии {session_id} истек и был удален")

    def _get_dialog_tester(self, session_id: str) -> Optional[DialogTester]:
        """Получить или создать DialogTester для сессии"""
        if DialogTester is None:
            logger.error("DialogTester not available")
            return None

        if session_id not in self._dialog_testers:
            try:
                tester = DialogTester()
                # Используем контекст из нашего сервиса
                tester.context = self.get_context(session_id)
                self._dialog_testers[session_id] = tester
            except Exception as e:
                logger.error(f"Failed to create DialogTester for session {session_id}: {e}")
                return None

        return self._dialog_testers[session_id]

    def get_context(self, session_id: str) -> DialogContext:
        """Получить контекст для сессии (создать если не существует)"""
        if session_id not in self._contexts:
            self._contexts[session_id] = DialogContext()
        return self._contexts[session_id]

    def clear_context(self, session_id: str):
        """Очистить контекст для сессии"""
        if session_id in self._contexts:
            self._contexts[session_id].clear()
            logger.info(f"Контекст сессии {session_id} очищен")
        if session_id in self._dialog_testers:
            # Очищаем контекст в DialogTester
            self._dialog_testers[session_id].context.clear()

    def _is_clear_command(self, message: str) -> bool:
        """Проверить, является ли сообщение командой очистки"""
        clear_keywords = [
            "очистить",
            "сбросить",
            "начать заново",
            "новый поиск",
            "очистить контекст",
            "сбросить параметры",
            "удалить все",
        ]
        message_lower = message.lower().strip()
        return any(keyword in message_lower for keyword in clear_keywords)

    def _has_new_search_marker(self, message: str) -> bool:
        """Проверить, содержит ли сообщение маркеры нового поиска"""
        new_search_markers = [
            "ищу",
            "хочу",
            "найди",
            "найти",
            "покажи",
            "покажите",
            "нужен",
            "нужна",
            "нужно",
            "нужны",
        ]
        message_lower = message.lower().strip()
        first_words = " ".join(message_lower.split()[:3])
        return any(
            marker in first_words or marker in message_lower for marker in new_search_markers
        )

    async def process_message(
        self, session_id: str, user_message: str
    ) -> Dict[str, Any]:
        """Обработать сообщение пользователя с учетом контекста

        Args:
            session_id: ID сессии
            user_message: Сообщение пользователя

        Returns:
            Результат обработки в формате:
            {
                "type": "ready_for_search" | "needs_clarification" | "confirmation" | "context_cleared" | ...
                "message": "текст ответа",
                "extracted_fields": {...},
                "show_search_button": bool,
                ...
            }
        """
        # Проверка таймаута
        context = self.get_context(session_id)
        if context.is_expired(timeout_minutes=self._context_timeout // 60):
            logger.info(f"Контекст сессии {session_id} истек, очищаем")
            context.clear()

        # Обновление активности
        context.update_activity()

        # Проверка на команду очистки
        if self._is_clear_command(user_message):
            self.clear_context(session_id)
            return {
                "type": "context_cleared",
                "message": "Контекст очищен. Можете начать новый поиск.",
                "show_search_button": False,
            }

        # Проверка на маркеры нового поиска
        if self._has_new_search_marker(user_message):
            # Если есть активный контекст - спросить подтверждение
            if context.extracted_fields:
                return {
                    "type": "confirm_clear_context",
                    "message": "У вас есть сохраненные характеристики. Очистить и начать новый поиск?",
                    "extracted_fields": context.extracted_fields.copy(),
                    "show_search_button": False,
                }
            else:
                # Нет контекста - просто очищаем
                context.clear()

        # Получаем DialogTester для обработки сообщения
        tester = self._get_dialog_tester(session_id)
        if tester is None:
            return {
                "type": "error",
                "message": "Ошибка инициализации сервиса диалогового извлечения",
                "show_search_button": False,
            }

        # Обрабатываем сообщение через DialogTester
        try:
            result = await tester.process_message(user_message)

            # Определяем, нужно ли показывать кнопку поиска
            show_search_button = result.get("type") in [
                "ready_for_search",
                "confirmation",
            ]

            # Добавляем информацию о кнопке поиска
            result["show_search_button"] = show_search_button

            # Добавляем извлеченные поля, если они есть
            if "extracted_fields" not in result and context.extracted_fields:
                result["extracted_fields"] = context.extracted_fields.copy()

            return result

        except Exception as e:
            logger.error(f"Error processing message for session {session_id}: {e}", exc_info=True)
            return {
                "type": "error",
                "message": f"Ошибка обработки сообщения: {str(e)}",
                "show_search_button": False,
            }

    async def perform_search(
        self, session_id: str, limit: int = 10
    ) -> tuple[List[ProductCard], Optional[float], Optional[float], Optional[float]]:
        """Выполнить поиск товаров по накопленным характеристикам

        Args:
            session_id: ID сессии
            limit: Количество результатов

        Returns:
            Tuple of (product_cards, search_time, vector_score, bm25_score)
        """
        context = self.get_context(session_id)
        if not context.extracted_fields:
            logger.warning(f"No extracted fields for session {session_id}")
            return [], None, None, None

        tester = self._get_dialog_tester(session_id)
        if tester is None:
            return [], None, None, None

        try:
            # Выполняем поиск через DialogTester
            search_results = await tester.perform_search(
                extracted_fields=context.extracted_fields, limit=limit
            )

            if not search_results:
                return [], None, None, None

            # Извлекаем метрики
            search_time = search_results.get("search_time")
            results = search_results.get("results", [])

            # Вычисляем средние scores
            vector_scores = [
                r.get("vector_score", 0.0) for r in results if r.get("vector_score")
            ]
            bm25_scores = [
                r.get("bm25_score", 0.0) for r in results if r.get("bm25_score")
            ]

            avg_vector_score = (
                sum(vector_scores) / len(vector_scores) if vector_scores else None
            )
            avg_bm25_score = sum(bm25_scores) / len(bm25_scores) if bm25_scores else None

            # Конвертируем в ProductCard
            product_cards = []
            for result in results:
                payload = result.get("payload", {})
                product_id = payload.get("product_id")
                if product_id:
                    # Создаем ProductCard из payload
                    # TODO: Получить полные данные из MySQL если нужно
                    product_card = ProductCard(
                        id=str(product_id),
                        name=payload.get("product_name", ""),
                        category=payload.get("category_name", ""),
                        price=payload.get("price"),
                        url=payload.get("url", ""),
                        short=payload.get("short", ""),
                        text=payload.get("text", ""),
                    )
                    product_cards.append(product_card)

            # Отмечаем, что поиск завершен
            context.search_completed = True

            return product_cards, search_time, avg_vector_score, avg_bm25_score

        except Exception as e:
            logger.error(f"Error performing search for session {session_id}: {e}", exc_info=True)
            return [], None, None, None

    def get_extracted_fields(self, session_id: str) -> Dict[str, str]:
        """Получить извлеченные поля для сессии"""
        context = self.get_context(session_id)
        return context.extracted_fields.copy()

    async def update_extracted_fields(
        self, session_id: str, fields: Dict[str, str], remove_empty: bool = False
    ):
        """Обновить извлеченные поля для сессии (для редактирования)"""
        context = self.get_context(session_id)
        tester = self._get_dialog_tester(session_id)
        extractor = tester.extractor if tester else None
        # Обновляем через метод update контекста
        await context.update(fields, remove_empty=remove_empty, extractor=extractor)
        context.update_activity()

    async def shutdown(self):
        """Остановить сервис и очистить ресурсы"""
        if self._cleanup_task and not self._cleanup_task.done():
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass


# Глобальный экземпляр сервиса
dialog_extraction_service = DialogExtractionService()

