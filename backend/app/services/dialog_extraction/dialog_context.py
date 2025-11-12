"""Dialog context for accumulating extracted product characteristics."""

import json
from datetime import datetime
from typing import Dict, List, Any, Optional

from app.core.logging import get_logger

logger = get_logger(__name__)


class DialogContext:
    """Контекст диалога для накопления извлеченных характеристик"""

    def __init__(self):
        self.extracted_fields: Dict[str, str] = {}
        self.conversation_history: List[Dict[str, Any]] = []  # Расширенная история диалога
        self.questions_asked: List[str] = []
        self.pending_clarification: Optional[Dict[str, Any]] = None  # Ожидаемый ответ на уточняющий вопрос
        self.search_completed: bool = False  # Флаг завершения поиска
        self.max_history_size: int = 5  # Максимальное количество сообщений в истории
        self.last_activity: datetime = datetime.now()  # Время последней активности
        self.pending_new_search_message: Optional[str] = None  # Сообщение пользователя, которое нужно обработать после очистки контекста
        self.explicitly_cleared: bool = False  # Флаг явной очистки контекста (через /clear_context)
        self.last_clear_timestamp: Optional[datetime] = None  # Время последней явной очистки

    def update_activity(self):
        """Обновить время последней активности"""
        self.last_activity = datetime.now()

    def is_expired(self, timeout_minutes: int = 5) -> bool:
        """Проверить, истек ли таймаут"""
        if not self.last_activity:
            return True
        elapsed = datetime.now() - self.last_activity
        return elapsed.total_seconds() > (timeout_minutes * 60)

    async def update(
        self,
        new_fields: Dict[str, str],
        remove_empty: bool = False,
        extractor=None,
    ):
        """Обновить извлеченные поля

        Args:
            new_fields: Новые поля для обновления
            remove_empty: Если True, пустые поля будут удалены из контекста
            extractor: Экземпляр CharacteristicsExtractor для проверки синонимов (опционально)
        """
        # Импортируем функцию поиска синонимов для проверки occasion
        try:
            from scripts.prompts.extraction.text_normalization import find_synonym, SYNONYMS_DICT
        except ImportError:
            logger.warning("text_normalization module not found, synonym checking disabled")
            find_synonym = None
            SYNONYMS_DICT = {}

        # Поля исключений (exclude_*) всегда обновляются
        exclude_fields = [
            "exclude_color",
            "exclude_material",
            "exclude_size",
            "exclude_style",
            "exclude_room",
            "exclude_purpose",
        ]

        for key, value in new_fields.items():
            if key in exclude_fields:
                # Поля исключений: сохраняем значение, даже если пустое (для очистки)
                if value and value.strip():
                    self.extracted_fields[key] = value.strip()
                elif key in self.extracted_fields:
                    # Очищаем поле исключения, если пришло пустое значение
                    del self.extracted_fields[key]
            elif key == "occasion" and value and value.strip():
                # Специальная обработка для occasion - проверка синонимов
                current_occasion = self.extracted_fields.get("occasion", "").strip()
                new_occasion = value.strip()

                if current_occasion and find_synonym:
                    # Проверяем, являются ли текущее и новое значение синонимами
                    current_normalized = current_occasion.lower()
                    new_normalized = new_occasion.lower()

                    # ШАГ 1: Проверка по словарю (быстро)
                    synonym_main = find_synonym(new_occasion)
                    if synonym_main and synonym_main == current_normalized:
                        # Новое значение - синоним текущего, сохраняем текущее
                        logger.debug(
                            f"'{new_occasion}' является синонимом '{current_occasion}' (словарь) → сохраняем '{current_occasion}'"
                        )
                        continue  # Не обновляем поле
                    # Проверяем обратное: является ли текущее значение синонимом нового
                    current_synonym_main = find_synonym(current_occasion)
                    if current_synonym_main and current_synonym_main == new_normalized:
                        # Текущее значение - синоним нового, сохраняем новое
                        logger.debug(
                            f"'{current_occasion}' является синонимом '{new_occasion}' (словарь) → обновляем на '{new_occasion}'"
                        )
                        self.extracted_fields[key] = new_occasion
                        continue
                    # Проверяем, находятся ли оба значения в одной группе синонимов
                    found_in_dict = False
                    for main, variants in SYNONYMS_DICT.items():
                        variants_lower = [v.lower() for v in variants]
                        if current_normalized in variants_lower and new_normalized in variants_lower:
                            # Оба значения в одной группе синонимов - сохраняем основное значение
                            logger.debug(
                                f"'{current_occasion}' и '{new_occasion}' являются синонимами ({main}) (словарь) → сохраняем '{main}'"
                            )
                            self.extracted_fields[key] = main
                            found_in_dict = True
                            break

                    # ШАГ 2: Если не найдено в словаре - проверка через LLM (fallback)
                    if not found_in_dict and extractor:
                        logger.debug("Синоним не найден в словаре → проверка через LLM...")
                        try:
                            is_synonym = await extractor.check_synonym_llm(current_occasion, new_occasion)
                            if is_synonym:
                                # LLM подтвердил, что это синонимы - сохраняем текущее значение
                                logger.debug(
                                    f"'{new_occasion}' является синонимом '{current_occasion}' (LLM) → сохраняем '{current_occasion}'"
                                )
                                continue  # Не обновляем поле
                        except Exception as e:
                            logger.warning(f"Ошибка при проверке синонимов через LLM: {e}")
                            # Продолжаем с обычной логикой

                # Обычная логика: обновляем значение
                self.extracted_fields[key] = new_occasion
            elif value and value.strip():
                # Обычные поля: сохраняем только если есть значение
                self.extracted_fields[key] = value.strip()
            elif remove_empty and key in self.extracted_fields:
                # Удаляем поле из контекста, если оно было отрицано (пустое значение)
                # НО не удаляем exclude_* поля здесь (они обрабатываются выше)
                # НЕ удаляем purpose и occasion, если они были в контексте и не были явно отрицаны
                if key not in ["purpose", "occasion"]:
                    del self.extracted_fields[key]
                else:
                    # Для purpose и occasion - удаляем только если явно отрицано
                    logger.debug(f"Поле {key} не удалено (сохранение purpose/occasion)")

        # Обновляем время активности
        self.update_activity()

    def get_context_text(self) -> str:
        """Получить текстовое представление контекста для промпта"""
        if not self.extracted_fields:
            return "Контекста нет."

        filled = {k: v for k, v in self.extracted_fields.items() if v}
        if not filled:
            return "Контекста нет."

        return f"Предыдущие данные:\n{json.dumps(filled, ensure_ascii=False, indent=2)}"

    def clear(self, explicit_clear: bool = False):
        """Очистить контекст
        
        Args:
            explicit_clear: Если True, это явная очистка (через /clear_context), 
                          при которой нужно игнорировать всю предыдущую историю
        """
        self.extracted_fields = {}
        self.conversation_history = []
        self.questions_asked = []
        self.pending_clarification = None
        self.search_completed = False
        self.last_activity = datetime.now()
        
        if explicit_clear:
            # При явной очистке устанавливаем флаг и сохраняем время очистки
            self.explicitly_cleared = True
            self.last_clear_timestamp = datetime.now()
            # При явной очистке НЕ сохраняем pending_new_search_message
            self.pending_new_search_message = None
            logger.info(f"Context explicitly cleared at {self.last_clear_timestamp.isoformat()}")
        else:
            # При обычной очистке (например, при новом запросе) сбрасываем флаг
            self.explicitly_cleared = False
            self.last_clear_timestamp = None
            # НЕ очищаем pending_new_search_message - он будет использован после очистки

    def has_name_or_category(self) -> bool:
        """Проверить наличие name или category"""
        name = self.extracted_fields.get("name", "").strip()
        category = self.extracted_fields.get("category", "").strip()
        return bool(name or category)

    def has_characteristics(self) -> bool:
        """Проверить наличие характеристик (material, color, size, purpose, style, room и т.д.)"""
        characteristic_fields = [
            "material",
            "color",
            "size",
            "purpose",
            "style",
            "room",
            "collection",
            "occasion",
            "quantity",
            "design_details",
            "features",
        ]
        return any(self.extracted_fields.get(field, "").strip() for field in characteristic_fields)

    def has_name(self) -> bool:
        """Проверить наличие name"""
        name = self.extracted_fields.get("name", "").strip()
        return bool(name)

    def add_to_history(
        self, user_message: str, system_response: Dict[str, Any], intent: str = None
    ):
        """Добавить сообщение в историю диалога

        Args:
            user_message: Сообщение пользователя
            system_response: Ответ системы (результат process_message)
            intent: Intent запроса (если известен)
        """
        history_entry = {
            "type": "user",
            "message": user_message,
            "timestamp": datetime.now().isoformat(),
            "intent": intent,
            "extracted_fields": self.extracted_fields.copy() if self.extracted_fields else {},
        }
        self.conversation_history.append(history_entry)

        # Добавляем ответ системы
        system_entry = {
            "type": "system",
            "response_type": system_response.get("type", "unknown"),
            "message": system_response.get("message", ""),
            "question": system_response.get("question", ""),
            "intent": intent,
            "extracted_fields": system_response.get("extracted_fields", {}).copy(),
            "timestamp": datetime.now().isoformat(),
        }
        self.conversation_history.append(system_entry)

        # Ограничиваем размер истории
        if len(self.conversation_history) > self.max_history_size:
            self.conversation_history = self.conversation_history[-self.max_history_size :]

    def get_recent_history(self, n: int = 3) -> List[Dict[str, Any]]:
        """Получить последние N сообщений из истории диалога

        Args:
            n: Количество последних сообщений (по умолчанию 3)

        Returns:
            Список последних сообщений
        """
        # Если контекст был явно очищен, возвращаем только сообщения после очистки
        if self.explicitly_cleared and self.last_clear_timestamp:
            filtered_history = [
                entry for entry in self.conversation_history
                if entry.get("timestamp") and 
                datetime.fromisoformat(entry["timestamp"]) >= self.last_clear_timestamp
            ]
            return (
                filtered_history[-n:]
                if len(filtered_history) >= n
                else filtered_history
            )
        
        return (
            self.conversation_history[-n:]
            if len(self.conversation_history) >= n
            else self.conversation_history
        )

    def get_history_text(self, n: int = 3) -> str:
        """Получить текстовое представление последних N сообщений для промпта

        Args:
            n: Количество последних сообщений

        Returns:
            Текстовое представление истории диалога
        """
        # get_recent_history уже учитывает explicitly_cleared и возвращает только сообщения после очистки
        recent = self.get_recent_history(n)
        if not recent:
            return "Истории диалога нет."

        history_lines = []
        for entry in recent:
            if entry.get("type") == "user":
                history_lines.append(f"Пользователь: {entry.get('message', '')}")
            elif entry.get("type") == "system":
                response_type = entry.get("response_type", "unknown")
                message = entry.get("message", "") or entry.get("question", "")
                if message:
                    history_lines.append(f"Система ({response_type}): {message[:100]}...")

        return "\n".join(history_lines)

