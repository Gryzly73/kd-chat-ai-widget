#!/usr/bin/env python3
"""
Тестовый скрипт для проверки классификации запросов и диалогового извлечения характеристик.

Использование:
    python test_dialog_extraction.py                    # Интерактивный режим
    python test_dialog_extraction.py --query "текст"   # Одиночный запрос
"""

import os
import sys
import json
import asyncio
import argparse
import re
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime

import requests
import pymysql
from pymysql.cursors import DictCursor

# Добавляем путь к корню проекта для импорта
project_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(project_root))

# Загружаем переменные окружения
from dotenv import load_dotenv
load_dotenv(project_root / '.env')

# Импортируем модуль нормализации
from scripts.prompts.extraction.text_normalization import (
    normalize_text, find_synonym, expand_keywords_with_synonyms,
    check_keywords_fuzzy, fuzzy_match_words
)

class SimpleLogger:
    """Простой логгер для вывода в консоль"""
    @staticmethod
    def debug(msg):
        # Debug сообщения не выводятся по умолчанию (можно включить через переменную окружения)
        if os.getenv('DEBUG', '').lower() in ('1', 'true', 'yes'):
            print(f"[DEBUG] {msg}")
    
    @staticmethod
    def info(msg):
        print(f"[INFO] {msg}")
    
    @staticmethod
    def warning(msg):
        print(f"[WARNING] {msg}")
    
    @staticmethod
    def error(msg):
        print(f"[ERROR] {msg}")

logger = SimpleLogger()


class DialogContext:
    """Контекст диалога для накопления извлеченных характеристик"""
    
    def __init__(self):
        self.extracted_fields: Dict[str, str] = {}
        self.conversation_history: List[Dict[str, Any]] = []  # Расширенная история диалога
        self.questions_asked: List[str] = []
        self.pending_clarification: Optional[Dict[str, Any]] = None  # Ожидаемый ответ на уточняющий вопрос
        self.search_completed: bool = False  # Флаг завершения поиска (для предложения уточнить характеристики после результата)
        self.max_history_size: int = 5  # Максимальное количество сообщений в истории
    
    async def update(self, new_fields: Dict[str, str], remove_empty: bool = False, extractor = None):
        """Обновить извлеченные поля
        
        Args:
            new_fields: Новые поля для обновления
            remove_empty: Если True, пустые поля будут удалены из контекста (для обработки отрицаний)
            extractor: Экземпляр CharacteristicsExtractor для проверки синонимов через LLM (опционально)
        """
        # C8: Импортируем функцию поиска синонимов для проверки occasion
        from scripts.prompts.extraction.text_normalization import find_synonym
        
        # Поля исключений (exclude_*) всегда обновляются, даже если пустые (для очистки)
        exclude_fields = ['exclude_color', 'exclude_material', 'exclude_size', 
                         'exclude_style', 'exclude_room', 'exclude_purpose']
        
        for key, value in new_fields.items():
            if key in exclude_fields:
                # Поля исключений: сохраняем значение, даже если пустое (для очистки)
                if value and value.strip():
                    self.extracted_fields[key] = value.strip()
                elif key in self.extracted_fields:
                    # Очищаем поле исключения, если пришло пустое значение
                    del self.extracted_fields[key]
            elif key == 'occasion' and value and value.strip():
                # C8: Специальная обработка для occasion - проверка синонимов
                current_occasion = self.extracted_fields.get('occasion', '').strip()
                new_occasion = value.strip()
                
                if current_occasion:
                    # Проверяем, являются ли текущее и новое значение синонимами
                    current_normalized = current_occasion.lower()
                    new_normalized = new_occasion.lower()
                    
                    # ШАГ 1: Проверка по словарю (быстро)
                    synonym_main = find_synonym(new_occasion)
                    if synonym_main and synonym_main == current_normalized:
                        # Новое значение - синоним текущего, сохраняем текущее
                        print(f"[Контекст] 🔄 '{new_occasion}' является синонимом '{current_occasion}' (словарь) → сохраняем '{current_occasion}'")
                        continue  # Не обновляем поле
                    # Проверяем обратное: является ли текущее значение синонимом нового
                    current_synonym_main = find_synonym(current_occasion)
                    if current_synonym_main and current_synonym_main == new_normalized:
                        # Текущее значение - синоним нового, сохраняем новое
                        print(f"[Контекст] 🔄 '{current_occasion}' является синонимом '{new_occasion}' (словарь) → обновляем на '{new_occasion}'")
                        self.extracted_fields[key] = new_occasion
                        continue
                    # Проверяем, находятся ли оба значения в одной группе синонимов
                    from scripts.prompts.extraction.text_normalization import SYNONYMS_DICT
                    found_in_dict = False
                    for main, variants in SYNONYMS_DICT.items():
                        variants_lower = [v.lower() for v in variants]
                        if current_normalized in variants_lower and new_normalized in variants_lower:
                            # Оба значения в одной группе синонимов - сохраняем основное значение
                            print(f"[Контекст] 🔄 '{current_occasion}' и '{new_occasion}' являются синонимами ({main}) (словарь) → сохраняем '{main}'")
                            self.extracted_fields[key] = main
                            found_in_dict = True
                            break
                    
                    # ШАГ 2: Если не найдено в словаре - проверка через LLM (fallback)
                    if not found_in_dict and extractor:
                        print(f"[Контекст] 🔍 Синоним не найден в словаре → проверка через LLM...")
                        try:
                            is_synonym = await extractor.check_synonym_llm(current_occasion, new_occasion)
                            if is_synonym:
                                # LLM подтвердил, что это синонимы - сохраняем текущее значение
                                print(f"[Контекст] 🔄 '{new_occasion}' является синонимом '{current_occasion}' (LLM) → сохраняем '{current_occasion}'")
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
                # C10: НЕ удаляем purpose и occasion, если они были в контексте и не были явно отрицаны
                # (они должны сохраняться между шагами)
                if key not in ['purpose', 'occasion']:
                    del self.extracted_fields[key]
                else:
                    # Для purpose и occasion - удаляем только если явно отрицано
                    print(f"[Контекст] ⚠️  Поле {key} не удалено (C10: сохранение purpose/occasion)")
    
    def get_context_text(self) -> str:
        """Получить текстовое представление контекста для промпта"""
        if not self.extracted_fields:
            return "Контекста нет."
        
        filled = {k: v for k, v in self.extracted_fields.items() if v}
        if not filled:
            return "Контекста нет."
        
        return f"Предыдущие данные:\n{json.dumps(filled, ensure_ascii=False, indent=2)}"
    
    def clear(self):
        """Очистить контекст"""
        self.extracted_fields = {}
        self.conversation_history = []
        self.questions_asked = []
        self.search_completed = False
    
    def has_name_or_category(self) -> bool:
        """Проверить наличие name или category"""
        name = self.extracted_fields.get('name', '').strip()
        category = self.extracted_fields.get('category', '').strip()
        return bool(name or category)
    
    def has_characteristics(self) -> bool:
        """Проверить наличие характеристик (material, color, size, purpose, style, room и т.д.)"""
        characteristic_fields = ['material', 'color', 'size', 'purpose', 'style', 'room', 
                                'collection', 'occasion', 'quantity', 'design_details', 'features']
        return any(self.extracted_fields.get(field, '').strip() for field in characteristic_fields)
    
    def has_name(self) -> bool:
        """Проверить наличие name"""
        name = self.extracted_fields.get('name', '').strip()
        return bool(name)
    
    def add_to_history(self, user_message: str, system_response: Dict[str, Any], intent: str = None):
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
            "extracted_fields": self.extracted_fields.copy() if self.extracted_fields else {}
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
            "timestamp": datetime.now().isoformat()
        }
        self.conversation_history.append(system_entry)
        
        # Ограничиваем размер истории
        if len(self.conversation_history) > self.max_history_size:
            self.conversation_history = self.conversation_history[-self.max_history_size:]
    
    def get_recent_history(self, n: int = 3) -> List[Dict[str, Any]]:
        """Получить последние N сообщений из истории диалога
        
        Args:
            n: Количество последних сообщений (по умолчанию 3)
        
        Returns:
            Список последних сообщений
        """
        return self.conversation_history[-n:] if len(self.conversation_history) >= n else self.conversation_history
    
    def get_history_text(self, n: int = 3) -> str:
        """Получить текстовое представление последних N сообщений для промпта
        
        Args:
            n: Количество последних сообщений
        
        Returns:
            Текстовое представление истории диалога
        """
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
        
        return "\n".join(history_lines) if history_lines else "Истории диалога нет."


class QueryClassifier:
    """Классификатор запросов пользователя"""
    
    # ОПТИМИЗАЦИЯ: Кэш промпта на уровне класса (загружается один раз)
    _prompt_cache = None
    
    def __init__(self):
        self.api_key = os.getenv('YANDEX_GPT_API_KEY')
        self.folder_id = os.getenv('YANDEX_GPT_FOLDER_ID')
        self.api_url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
        
        # ОПТИМИЗАЦИЯ: Кэш результатов классификации (ключ: query, значение: результат)
        self._classification_cache: Dict[str, Dict[str, Any]] = {}
        
        # Загружаем промпт классификации (кэшируем на уровне класса)
        if QueryClassifier._prompt_cache is None:
            prompt_path = Path(__file__).parent.parent / 'prompts' / 'classification_prompt.txt'
            if prompt_path.exists():
                with open(prompt_path, 'r', encoding='utf-8') as f:
                    QueryClassifier._prompt_cache = f.read()
            else:
                logger.error(f"Промпт классификации не найден: {prompt_path}")
                QueryClassifier._prompt_cache = ""
        
        self.prompt = QueryClassifier._prompt_cache
    
    def _get_classification_cache_key(self, query: str) -> str:
        """Получить ключ кэша для запроса"""
        import hashlib
        # Нормализуем запрос (приводим к нижнему регистру и убираем лишние пробелы)
        normalized_query = query.lower().strip()
        return hashlib.md5(normalized_query.encode('utf-8')).hexdigest()
    
    async def classify(self, query: str) -> Dict[str, Any]:
        """Классифицировать запрос пользователя (с кэшированием)"""
        if not self.api_key or not self.folder_id:
            logger.error("YANDEX_GPT_API_KEY или YANDEX_GPT_FOLDER_ID не установлены")
            return {"intent": "text_only", "slots": {}, "confidence": 0.0, "error": "API keys missing"}
        
        # ОПТИМИЗАЦИЯ: Проверяем кэш
        cache_key = self._get_classification_cache_key(query)
        if cache_key in self._classification_cache:
            logger.debug(f"[CACHE] Использован кэш классификации для запроса (hash: {cache_key[:8]}...)")
            return self._classification_cache[cache_key].copy()
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "modelUri": f"gpt://{self.folder_id}/yandexgpt/latest",
            "completionOptions": {
                "stream": False,
                "temperature": 0.1,
                "maxTokens": 200
            },
            "messages": [
                {
                    "role": "system",
                    "text": self.prompt
                },
                {
                    "role": "user",
                    "text": query
                }
            ]
        }
        
        try:
            # ОПТИМИЗАЦИЯ: Оборачиваем синхронный HTTP запрос в thread для неблокирующего выполнения
            def _make_request():
                return requests.post(
                    self.api_url,
                    headers=headers,
                    json=payload,
                    timeout=30,
                    proxies={"http": None, "https": None}
                )
            
            response = await asyncio.to_thread(_make_request)
            
            if response.status_code != 200:
                logger.error(f"Ошибка YandexGPT API: {response.status_code} - {response.text}")
                return {"intent": "text_only", "slots": {}, "confidence": 0.0, "error": f"API error: {response.status_code}"}
            
            data = response.json()
            extracted_text = data['result']['alternatives'][0]['message']['text'].strip()
            
            # Убираем markdown форматирование
            cleaned_text = extracted_text
            if cleaned_text.startswith('```'):
                cleaned_text = cleaned_text.split('```')[1].strip()
                if cleaned_text.startswith('json'):
                    cleaned_text = cleaned_text[4:].strip()
            
            # Парсим JSON
            try:
                result = json.loads(cleaned_text)
                # ОПТИМИЗАЦИЯ: Сохраняем в кэш
                self._classification_cache[cache_key] = result.copy()
                # Ограничиваем размер кэша (оставляем последние 100 записей)
                if len(self._classification_cache) > 100:
                    # Удаляем самые старые записи (простая стратегия - удаляем первые 20)
                    keys_to_remove = list(self._classification_cache.keys())[:20]
                    for key in keys_to_remove:
                        del self._classification_cache[key]
                return result
            except json.JSONDecodeError as e:
                logger.error(f"Ошибка парсинга JSON: {e}")
                logger.error(f"Ответ API: {extracted_text}")
                error_result = {"intent": "text_only", "slots": {}, "confidence": 0.0, "error": f"JSON parse error: {e}"}
                # Не кэшируем ошибки
                return error_result
                
        except Exception as e:
            logger.error(f"Ошибка при классификации: {e}")
            error_result = {"intent": "text_only", "slots": {}, "confidence": 0.0, "error": str(e)}
            # Не кэшируем ошибки
            return error_result


class ClarificationQuestionGenerator:
    """Генератор уточняющих вопросов с помощью LLM"""
    
    # ОПТИМИЗАЦИЯ: Кэш промптов на уровне класса (загружаются один раз)
    _question_prompt_cache = None
    _confirmation_prompt_cache = None
    
    def __init__(self):
        self.api_key = os.getenv('YANDEX_GPT_API_KEY')
        self.folder_id = os.getenv('YANDEX_GPT_FOLDER_ID')
        self.api_url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
        
        # Загружаем промпт генерации вопросов (кэшируем на уровне класса)
        if ClarificationQuestionGenerator._question_prompt_cache is None:
            prompt_path = Path(__file__).parent.parent / 'prompts' / 'clarification_question_prompt.txt'
            if prompt_path.exists():
                with open(prompt_path, 'r', encoding='utf-8') as f:
                    ClarificationQuestionGenerator._question_prompt_cache = f.read()
            else:
                logger.error(f"Промпт генерации вопросов не найден: {prompt_path}")
                ClarificationQuestionGenerator._question_prompt_cache = ""
        
        self.question_prompt_template = ClarificationQuestionGenerator._question_prompt_cache
        
        # Загружаем промпт подтверждения (кэшируем на уровне класса)
        if ClarificationQuestionGenerator._confirmation_prompt_cache is None:
            confirmation_prompt_path = Path(__file__).parent.parent / 'prompts' / 'confirmation_prompt.txt'
            if confirmation_prompt_path.exists():
                with open(confirmation_prompt_path, 'r', encoding='utf-8') as f:
                    ClarificationQuestionGenerator._confirmation_prompt_cache = f.read()
            else:
                logger.error(f"Промпт подтверждения не найден: {confirmation_prompt_path}")
                ClarificationQuestionGenerator._confirmation_prompt_cache = ""
        
        self.confirmation_prompt_template = ClarificationQuestionGenerator._confirmation_prompt_cache
    
    async def generate_question(self, current_query: str, context: DialogContext, confidence: float) -> Optional[Dict[str, Any]]:
        """Сгенерировать уточняющий вопрос для пользователя
        
        Returns:
            dict с полями: question, question_type, suggested_options или None
        """
        if not self.api_key or not self.folder_id:
            return None
        
        if not context or not context.extracted_fields:
            return None
        
        # Формируем контекст для генерации вопроса
        context_fields = json.dumps({k: v for k, v in context.extracted_fields.items() if v}, ensure_ascii=False, indent=2)
        
        system_prompt = self.question_prompt_template.format(
            context_fields=context_fields,
            current_query=current_query,
            confidence=f"{confidence:.2f}"
        )
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "modelUri": f"gpt://{self.folder_id}/yandexgpt/latest",
            "completionOptions": {
                "stream": False,
                "temperature": 0.3,
                "maxTokens": 200
            },
            "messages": [
                {
                    "role": "system",
                    "text": system_prompt
                },
                {
                    "role": "user",
                    "text": f"Сгенерируй уточняющий вопрос для запроса: {current_query}"
                }
            ]
        }
        
        try:
            # ОПТИМИЗАЦИЯ: Оборачиваем синхронный HTTP запрос в thread для неблокирующего выполнения
            def _make_request():
                return requests.post(
                    self.api_url,
                    headers=headers,
                    json=payload,
                    timeout=30,
                    proxies={"http": None, "https": None}
                )
            
            response = await asyncio.to_thread(_make_request)
            
            if response.status_code != 200:
                logger.error(f"Ошибка YandexGPT API при генерации вопроса: {response.status_code}")
                return None
            
            data = response.json()
            extracted_text = data['result']['alternatives'][0]['message']['text'].strip()
            
            # Убираем markdown форматирование
            cleaned_text = extracted_text
            if cleaned_text.startswith('```'):
                cleaned_text = cleaned_text.split('```')[1].strip()
                if cleaned_text.startswith('json'):
                    cleaned_text = cleaned_text[4:].strip()
            
            # Парсим JSON
            try:
                result = json.loads(cleaned_text)
                return {
                    "question": result.get('question', ''),
                    "question_type": result.get('question_type', 'product_clarification'),
                    "suggested_options": result.get('suggested_options')
                }
            except json.JSONDecodeError as e:
                logger.error(f"Ошибка парсинга JSON генерации вопроса: {e}")
                logger.error(f"Ответ API: {extracted_text}")
                return None
                
        except Exception as e:
            logger.error(f"Ошибка при генерации вопроса: {e}")
            return None


class CharacteristicsConfirmationGenerator:
    """Генератор сообщений для подтверждения характеристик товара"""
    
    # ОПТИМИЗАЦИЯ: Кэш промпта на уровне класса (загружается один раз)
    _confirmation_prompt_cache = None
    
    def __init__(self):
        self.api_key = os.getenv('YANDEX_GPT_API_KEY')
        self.folder_id = os.getenv('YANDEX_GPT_FOLDER_ID')
        self.api_url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
        
        # Загружаем промпт подтверждения (кэшируем на уровне класса)
        if CharacteristicsConfirmationGenerator._confirmation_prompt_cache is None:
            prompt_path = Path(__file__).parent.parent / 'prompts' / 'confirmation_prompt.txt'
            if prompt_path.exists():
                with open(prompt_path, 'r', encoding='utf-8') as f:
                    CharacteristicsConfirmationGenerator._confirmation_prompt_cache = f.read()
            else:
                logger.error(f"Промпт подтверждения не найден: {prompt_path}")
                CharacteristicsConfirmationGenerator._confirmation_prompt_cache = ""
        
        self.confirmation_prompt_template = CharacteristicsConfirmationGenerator._confirmation_prompt_cache
    
    async def generate_confirmation(self, extracted_fields: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Сгенерировать сообщение для подтверждения характеристик
        
        Returns:
            dict с полями: message, question_type, suggested_options или None
        """
        if not self.api_key or not self.folder_id:
            return None
        
        if not extracted_fields:
            return None
        
        # Формируем характеристики
        fields_json = json.dumps({k: v for k, v in extracted_fields.items() if v}, ensure_ascii=False, indent=2)
        
        system_prompt = self.confirmation_prompt_template.format(
            extracted_fields=fields_json
        )
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "modelUri": f"gpt://{self.folder_id}/yandexgpt/latest",
            "completionOptions": {
                "stream": False,
                "temperature": 0.3,
                "maxTokens": 300
            },
            "messages": [
                {
                    "role": "system",
                    "text": system_prompt
                },
                {
                    "role": "user",
                    "text": "Сгенерируй сообщение для подтверждения характеристик товара"
                }
            ]
        }
        
        try:
            response = requests.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=30,
                proxies={"http": None, "https": None}
            )
            
            if response.status_code != 200:
                logger.error(f"Ошибка YandexGPT API при генерации подтверждения: {response.status_code}")
                return None
            
            data = response.json()
            extracted_text = data['result']['alternatives'][0]['message']['text'].strip()
            
            # Убираем markdown форматирование
            cleaned_text = extracted_text
            if cleaned_text.startswith('```'):
                cleaned_text = cleaned_text.split('```')[1].strip()
                if cleaned_text.startswith('json'):
                    cleaned_text = cleaned_text[4:].strip()
            
            # Парсим JSON
            try:
                result = json.loads(cleaned_text)
                return {
                    "message": result.get('message', ''),
                    "question_type": result.get('question_type', 'characteristics_confirmation'),
                    "suggested_options": result.get('suggested_options')
                }
            except json.JSONDecodeError as e:
                logger.error(f"Ошибка парсинга JSON подтверждения: {e}")
                logger.error(f"Ответ API: {extracted_text}")
                return None
                
        except Exception as e:
            logger.error(f"Ошибка при генерации подтверждения: {e}")
            return None


class ClarificationAnalyzer:
    """Анализатор уточнений характеристик товара с помощью LLM"""
    
    def __init__(self):
        self.api_key = os.getenv('YANDEX_GPT_API_KEY')
        self.folder_id = os.getenv('YANDEX_GPT_FOLDER_ID')
        self.api_url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
        
        # Загружаем промпт анализа уточнений
        # Файлы промптов находятся в scripts/prompts/prompts/
        prompt_path = Path(__file__).parent.parent / 'prompts' / 'clarification_analysis_prompt.txt'
        if prompt_path.exists():
            with open(prompt_path, 'r', encoding='utf-8') as f:
                self.analysis_prompt_template = f.read()
        else:
            logger.error(f"Промпт анализа уточнений не найден: {prompt_path}")
            self.analysis_prompt_template = ""
    
    async def analyze_clarification(self, current_query: str, context: Optional[DialogContext]) -> Tuple[bool, float, str, Optional[str]]:
        """Проанализировать, является ли запрос уточнением к поиску товаров
        
        Returns:
            tuple: (is_clarification: bool, confidence: float, reason: str, clarifies_field: str|None)
        """
        if not self.api_key or not self.folder_id:
            logger.warning("API ключи не установлены, используем эвристики")
            return False, 0.5, "API недоступен", None
        
        if not context or not context.extracted_fields:
            return False, 1.0, "Нет контекста поиска", None
        
        # Формируем контекст для анализа
        context_fields = json.dumps({k: v for k, v in context.extracted_fields.items() if v}, ensure_ascii=False, indent=2)
        
        system_prompt = self.analysis_prompt_template.format(
            context_fields=context_fields,
            current_query=current_query
        )
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "modelUri": f"gpt://{self.folder_id}/yandexgpt/latest",
            "completionOptions": {
                "stream": False,
                "temperature": 0.1,
                "maxTokens": 200
            },
            "messages": [
                {
                    "role": "system",
                    "text": system_prompt
                },
                {
                    "role": "user",
                    "text": f"Проанализируй запрос: {current_query}"
                }
            ]
        }
        
        try:
            # ОПТИМИЗАЦИЯ: Оборачиваем синхронный HTTP запрос в thread для неблокирующего выполнения
            def _make_request():
                return requests.post(
                    self.api_url,
                    headers=headers,
                    json=payload,
                    timeout=30,
                    proxies={"http": None, "https": None}
                )
            
            response = await asyncio.to_thread(_make_request)
            
            if response.status_code != 200:
                logger.error(f"Ошибка YandexGPT API: {response.status_code}")
                return False, 0.5, "Ошибка API", None
            
            data = response.json()
            extracted_text = data['result']['alternatives'][0]['message']['text'].strip()
            
            # Убираем markdown форматирование
            cleaned_text = extracted_text
            if cleaned_text.startswith('```'):
                cleaned_text = cleaned_text.split('```')[1].strip()
                if cleaned_text.startswith('json'):
                    cleaned_text = cleaned_text[4:].strip()
            
            # Парсим JSON
            try:
                result = json.loads(cleaned_text)
                is_clarification = result.get('is_clarification', False)
                confidence = float(result.get('confidence', 0.5))
                reason = result.get('reason', 'Не указано')
                clarifies_field = result.get('clarifies_field')
                return is_clarification, confidence, reason, clarifies_field
            except json.JSONDecodeError as e:
                logger.error(f"Ошибка парсинга JSON анализа уточнений: {e}")
                logger.error(f"Ответ API: {extracted_text}")
                return False, 0.5, f"Ошибка парсинга: {e}", None
                
        except Exception as e:
            logger.error(f"Ошибка при анализе уточнений: {e}")
            return False, 0.5, f"Ошибка: {e}", None


class QueryIntentAnalyzer:
    """Анализатор намерения запроса с помощью LLM"""
    
    # ОПТИМИЗАЦИЯ: Кэш промпта на уровне класса (загружается один раз)
    _analysis_prompt_cache = None
    
    def __init__(self):
        self.api_key = os.getenv('YANDEX_GPT_API_KEY')
        self.folder_id = os.getenv('YANDEX_GPT_FOLDER_ID')
        self.api_url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
        
        # Загружаем промпт анализа намерения (кэшируем на уровне класса)
        if QueryIntentAnalyzer._analysis_prompt_cache is None:
            prompt_path = Path(__file__).parent.parent / 'prompts' / 'query_intent_analysis_prompt.txt'
            if prompt_path.exists():
                with open(prompt_path, 'r', encoding='utf-8') as f:
                    QueryIntentAnalyzer._analysis_prompt_cache = f.read()
            else:
                logger.error(f"Промпт анализа намерения не найден: {prompt_path}")
                QueryIntentAnalyzer._analysis_prompt_cache = ""
        
        self.analysis_prompt_template = QueryIntentAnalyzer._analysis_prompt_cache
    
    async def analyze(self, current_query: str, previous_context: Optional[DialogContext]) -> Tuple[bool, float, str]:
        """Проанализировать, является ли запрос новым или уточнением
        
        Returns:
            tuple: (is_new_query: bool, confidence: float, reason: str)
        """
        if not self.api_key or not self.folder_id:
            logger.warning("API ключи не установлены, используем эвристики")
            return False, 0.5, "API недоступен"
        
        if not previous_context or not previous_context.extracted_fields:
            return True, 1.0, "Нет предыдущего контекста"
        
        # Формируем контекст для анализа
        context_text = previous_context.get_context_text()
        
        system_prompt = self.analysis_prompt_template.format(
            previous_context=context_text,
            current_query=current_query
        )
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "modelUri": f"gpt://{self.folder_id}/yandexgpt/latest",
            "completionOptions": {
                "stream": False,
                "temperature": 0.1,
                "maxTokens": 200
            },
            "messages": [
                {
                    "role": "system",
                    "text": system_prompt
                },
                {
                    "role": "user",
                    "text": f"Проанализируй запрос: {current_query}"
                }
            ]
        }
        
        try:
            # ОПТИМИЗАЦИЯ: Оборачиваем синхронный HTTP запрос в thread для неблокирующего выполнения
            def _make_request():
                return requests.post(
                    self.api_url,
                    headers=headers,
                    json=payload,
                    timeout=30,
                    proxies={"http": None, "https": None}
                )
            
            response = await asyncio.to_thread(_make_request)
            
            if response.status_code != 200:
                logger.error(f"Ошибка YandexGPT API: {response.status_code}")
                return False, 0.5, "Ошибка API"
            
            data = response.json()
            extracted_text = data['result']['alternatives'][0]['message']['text'].strip()
            
            # Убираем markdown форматирование
            cleaned_text = extracted_text
            if cleaned_text.startswith('```'):
                cleaned_text = cleaned_text.split('```')[1].strip()
                if cleaned_text.startswith('json'):
                    cleaned_text = cleaned_text[4:].strip()
            
            # Парсим JSON
            try:
                result = json.loads(cleaned_text)
                is_new = result.get('is_new_query', False)
                confidence = float(result.get('confidence', 0.5))
                reason = result.get('reason', 'Не указано')
                return is_new, confidence, reason
            except json.JSONDecodeError as e:
                logger.error(f"Ошибка парсинга JSON анализа: {e}")
                logger.error(f"Ответ API: {extracted_text}")
                return False, 0.5, f"Ошибка парсинга: {e}"
                
        except Exception as e:
            logger.error(f"Ошибка при анализе намерения: {e}")
            return False, 0.5, f"Ошибка: {e}"


class ContextualIntentAnalyzer:
    """Анализатор намерений пользователя на основе контекста диалога"""
    
    # ОПТИМИЗАЦИЯ: Кэш промпта на уровне класса (загружается один раз)
    _analysis_prompt_cache = None
    
    def __init__(self):
        self.api_key = os.getenv('YANDEX_GPT_API_KEY')
        self.folder_id = os.getenv('YANDEX_GPT_FOLDER_ID')
        self.api_url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
        
        # ОПТИМИЗАЦИЯ: Кэш результатов контекстного анализа (ключ: hash запроса + контекст, значение: результат)
        self._contextual_analysis_cache: Dict[str, Dict[str, Any]] = {}
        
        # Загружаем промпт для контекстного анализа (кэшируем на уровне класса)
        if ContextualIntentAnalyzer._analysis_prompt_cache is None:
            prompt_path = Path(__file__).parent.parent / 'prompts' / 'contextual_analysis_prompt.txt'
            if prompt_path.exists():
                with open(prompt_path, 'r', encoding='utf-8') as f:
                    ContextualIntentAnalyzer._analysis_prompt_cache = f.read()
            else:
                logger.warning(f"Промпт для контекстного анализа не найден: {prompt_path}")
                ContextualIntentAnalyzer._analysis_prompt_cache = ""
        
        self.analysis_prompt_template = ContextualIntentAnalyzer._analysis_prompt_cache
    
    def _get_contextual_cache_key(self, current_query: str, context: Optional[DialogContext], conversation_history: Optional[List[Dict[str, Any]]]) -> str:
        """Получить ключ кэша для контекстного анализа"""
        import hashlib
        # Формируем ключ из запроса, контекста и истории
        context_str = ""
        if context and context.extracted_fields:
            context_str = json.dumps(context.extracted_fields, sort_keys=True, ensure_ascii=False)
        history_str = ""
        if conversation_history:
            history_str = json.dumps(conversation_history, sort_keys=True, ensure_ascii=False)
        cache_input = f"{current_query}|{context_str}|{history_str}"
        return hashlib.md5(cache_input.encode('utf-8')).hexdigest()
    
    async def analyze(
        self, 
        current_query: str, 
        context: Optional[DialogContext],
        conversation_history: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """Проанализировать запрос в контексте диалога (с кэшированием)
        
        Args:
            current_query: Текущий запрос пользователя
            context: Контекст диалога (DialogContext)
            conversation_history: История диалога (если не указана, берется из context)
        
        Returns:
            Dict с результатами анализа
        """
        if not self.api_key or not self.folder_id:
            logger.warning("API ключи не установлены, используем fallback")
            return self._fallback_analysis(current_query, context)
        
        # Получаем историю диалога
        if conversation_history is None and context:
            conversation_history = context.get_recent_history(3)
        
        # ОПТИМИЗАЦИЯ: Проверяем кэш
        cache_key = self._get_contextual_cache_key(current_query, context, conversation_history)
        if cache_key in self._contextual_analysis_cache:
            logger.debug(f"[CACHE] Использован кэш контекстного анализа для запроса (hash: {cache_key[:8]}...)")
            return self._contextual_analysis_cache[cache_key].copy()
        
        # Получаем текущий контекст
        current_context_text = context.get_context_text() if context else "Контекста нет."
        history_text = context.get_history_text(3) if context else "Истории диалога нет."
        
        # Формируем промпт
        system_prompt = self.analysis_prompt_template.format(
            conversation_history=history_text,
            current_query=current_query,
            current_context=current_context_text
        )
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "modelUri": f"gpt://{self.folder_id}/yandexgpt/latest",
            "completionOptions": {
                "stream": False,
                "temperature": 0.1,
                "maxTokens": 500
            },
            "messages": [
                {
                    "role": "system",
                    "text": system_prompt
                },
                {
                    "role": "user",
                    "text": f"Проанализируй запрос в контексте диалога: {current_query}"
                }
            ]
        }
        
        try:
            # ОПТИМИЗАЦИЯ: Оборачиваем синхронный HTTP запрос в thread для неблокирующего выполнения
            def _make_request():
                resp = requests.post(self.api_url, headers=headers, json=payload, timeout=10)
                resp.raise_for_status()
                return resp
            
            response = await asyncio.to_thread(_make_request)
            result = response.json()
            
            # Извлекаем ответ из альтернатив
            alternatives = result.get('result', {}).get('alternatives', [])
            if not alternatives:
                logger.warning("Нет альтернатив в ответе LLM")
                return self._fallback_analysis(current_query, context)
            
            text = alternatives[0].get('message', {}).get('text', '').strip()
            
            # Парсим JSON из ответа
            try:
                # Ищем JSON в тексте
                json_start = text.find('{')
                json_end = text.rfind('}') + 1
                if json_start >= 0 and json_end > json_start:
                    json_text = text[json_start:json_end]
                    analysis_result = json.loads(json_text)
                    # ОПТИМИЗАЦИЯ: Сохраняем в кэш
                    self._contextual_analysis_cache[cache_key] = analysis_result.copy()
                    # Ограничиваем размер кэша (оставляем последние 50 записей)
                    if len(self._contextual_analysis_cache) > 50:
                        # Удаляем самые старые записи (простая стратегия - удаляем первые 10)
                        keys_to_remove = list(self._contextual_analysis_cache.keys())[:10]
                        for key in keys_to_remove:
                            del self._contextual_analysis_cache[key]
                    return analysis_result
                else:
                    logger.warning(f"Не найден JSON в ответе LLM: {text[:200]}")
                    return self._fallback_analysis(current_query, context)
            except json.JSONDecodeError as e:
                logger.warning(f"Ошибка парсинга JSON: {e}, текст: {text[:200]}")
                return self._fallback_analysis(current_query, context)
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Ошибка запроса к YandexGPT: {e}")
            return self._fallback_analysis(current_query, context)
        except Exception as e:
            logger.error(f"Неожиданная ошибка в контекстном анализе: {e}")
            return self._fallback_analysis(current_query, context)
    
    def _fallback_analysis(self, current_query: str, context: Optional[DialogContext]) -> Dict[str, Any]:
        """Fallback анализ при отсутствии API или ошибке"""
        has_context = context and context.extracted_fields
        
        return {
            "intent": "search_products" if has_context else "text_only",
            "is_new_query": not has_context,
            "is_clarification": has_context,
            "is_ambiguous": False,
            "has_inheritance": False,
            "inherited_fields": None,
            "exclude_fields": None,
            "should_accumulate_exclude": False,
            "is_full_reset": False,
            "is_product_question": False,
            "confidence": 0.5,
            "reason": "Fallback анализ (API недоступен)"
        }


class CharacteristicsExtractor:
    """Извлекатель характеристик товара из запросов пользователя"""
    
    # Кэш промптов на уровне класса (загружаются один раз)
    _base_prompt_cache = None
    _synonym_check_prompt_cache = None
    
    def __init__(self):
        self.api_key = os.getenv('YANDEX_GPT_API_KEY')
        self.folder_id = os.getenv('YANDEX_GPT_FOLDER_ID')
        self.api_url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
        
        # Кэш результатов извлечения (ключ: hash запроса + контекст, значение: результат)
        self._extraction_cache: Dict[str, Dict[str, str]] = {}
        
        # ОПТИМИЗАЦИЯ: Кэш результатов проверки синонимов (ключ: (word1, word2), значение: bool)
        self._synonym_check_cache: Dict[Tuple[str, str], bool] = {}
        
        # Загружаем промпт извлечения (кэшируем на уровне класса)
        if CharacteristicsExtractor._base_prompt_cache is None:
            prompt_path = Path(__file__).parent.parent / 'prompts' / 'dialog_extraction_prompt.txt'
            if prompt_path.exists():
                with open(prompt_path, 'r', encoding='utf-8') as f:
                    CharacteristicsExtractor._base_prompt_cache = f.read()
            else:
                logger.error(f"Промпт извлечения не найден: {prompt_path}")
                CharacteristicsExtractor._base_prompt_cache = ""
        
        self.base_prompt = CharacteristicsExtractor._base_prompt_cache
        
        # Загружаем промпт проверки синонимов (кэшируем на уровне класса)
        if CharacteristicsExtractor._synonym_check_prompt_cache is None:
            synonym_prompt_path = Path(__file__).parent.parent / 'prompts' / 'synonym_check_prompt.txt'
            if synonym_prompt_path.exists():
                with open(synonym_prompt_path, 'r', encoding='utf-8') as f:
                    CharacteristicsExtractor._synonym_check_prompt_cache = f.read()
            else:
                logger.warning(f"Промпт проверки синонимов не найден: {synonym_prompt_path}")
                CharacteristicsExtractor._synonym_check_prompt_cache = ""
        
        self.synonym_check_prompt = CharacteristicsExtractor._synonym_check_prompt_cache
    
    def _get_cache_key(self, query: str, context: Optional[DialogContext] = None) -> str:
        """Получить ключ кэша для запроса и контекста"""
        import hashlib
        # Формируем ключ из запроса и контекста
        context_str = ""
        if context and context.extracted_fields:
            # Используем только ключи и значения полей (без истории диалога для упрощения)
            context_str = json.dumps(context.extracted_fields, sort_keys=True, ensure_ascii=False)
        cache_input = f"{query}|{context_str}"
        return hashlib.md5(cache_input.encode('utf-8')).hexdigest()
    
    async def extract(self, query: str, context: Optional[DialogContext] = None) -> Dict[str, str]:
        """Извлечь характеристики из запроса пользователя (с кэшированием)"""
        if not self.api_key or not self.folder_id:
            logger.error("YANDEX_GPT_API_KEY или YANDEX_GPT_FOLDER_ID не установлены")
            return {}
        
        # Проверяем кэш
        cache_key = self._get_cache_key(query, context)
        if cache_key in self._extraction_cache:
            logger.debug(f"[CACHE] Использован кэш извлечения для запроса (hash: {cache_key[:8]}...)")
            return self._extraction_cache[cache_key].copy()
        
        # Формируем промпт с контекстом
        if context and context.extracted_fields:
            context_text = context.get_context_text()
            system_prompt = f"{self.base_prompt}\n\n{context_text}\n\nЕсли в предыдущих данных уже есть поля, дополни их новыми значениями из текущего запроса."
        else:
            system_prompt = self.base_prompt
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "modelUri": f"gpt://{self.folder_id}/yandexgpt/latest",
            "completionOptions": {
                "stream": False,
                "temperature": 0.1,
                "maxTokens": 300
            },
            "messages": [
                {
                    "role": "system",
                    "text": system_prompt
                },
                {
                    "role": "user",
                    "text": query
                }
            ]
        }
        
        try:
            # ОПТИМИЗАЦИЯ: Оборачиваем синхронный HTTP запрос в thread для неблокирующего выполнения
            def _make_request():
                return requests.post(
                    self.api_url,
                    headers=headers,
                    json=payload,
                    timeout=30,
                    proxies={"http": None, "https": None}
                )
            
            response = await asyncio.to_thread(_make_request)
            
            if response.status_code != 200:
                logger.error(f"Ошибка YandexGPT API: {response.status_code} - {response.text}")
                return {}
            
            data = response.json()
            extracted_text = data['result']['alternatives'][0]['message']['text'].strip()
            
            # Убираем markdown форматирование
            cleaned_text = extracted_text
            if cleaned_text.startswith('```'):
                cleaned_text = cleaned_text.split('```')[1].strip()
                if cleaned_text.startswith('json'):
                    cleaned_text = cleaned_text[4:].strip()
            
            # Парсим JSON
            try:
                result = json.loads(cleaned_text)
                # Преобразуем все значения в строки и убираем None
                extracted_result = {k: (str(v) if v is not None else "") for k, v in result.items()}
                
                # Сохраняем в кэш
                self._extraction_cache[cache_key] = extracted_result.copy()
                # Ограничиваем размер кэша (оставляем последние 100 записей)
                if len(self._extraction_cache) > 100:
                    # Удаляем самые старые записи (простая стратегия - удаляем первые 20)
                    keys_to_remove = list(self._extraction_cache.keys())[:20]
                    for key in keys_to_remove:
                        del self._extraction_cache[key]
                
                return extracted_result
            except json.JSONDecodeError as e:
                logger.error(f"Ошибка парсинга JSON: {e}")
                logger.error(f"Ответ API: {extracted_text}")
                return {}
                
        except Exception as e:
            logger.error(f"Ошибка при извлечении характеристик: {e}")
            return {}
    
    async def check_synonym_llm(self, word1: str, word2: str) -> bool:
        """Проверить через LLM, являются ли два слова синонимами (с кэшированием)
        
        Args:
            word1: Первое слово (текущее значение)
            word2: Второе слово (новое значение)
            
        Returns:
            True если слова являются синонимами, False иначе
        """
        if not self.api_key or not self.folder_id or not self.synonym_check_prompt:
            return False
        
        # ОПТИМИЗАЦИЯ: Проверяем кэш (нормализуем слова для кэша)
        word1_norm = word1.lower().strip()
        word2_norm = word2.lower().strip()
        # Используем упорядоченный ключ (меньшее слово первым) для независимости от порядка
        cache_key = (min(word1_norm, word2_norm), max(word1_norm, word2_norm))
        if cache_key in self._synonym_check_cache:
            logger.debug(f"[CACHE] Использован кэш проверки синонимов для ({word1_norm}, {word2_norm})")
            return self._synonym_check_cache[cache_key]
        
        try:
            # Формируем промпт с конкретными словами
            user_prompt = f"Первое слово: {word1}\nВторое слово: {word2}"
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "modelUri": f"gpt://{self.folder_id}/yandexgpt/latest",
                "completionOptions": {
                    "stream": False,
                    "temperature": 0.1,
                    "maxTokens": 10
                },
                "messages": [
                    {
                        "role": "system",
                        "text": self.synonym_check_prompt
                    },
                    {
                        "role": "user",
                        "text": user_prompt
                    }
                ]
            }
            
            # ОПТИМИЗАЦИЯ: Оборачиваем синхронный HTTP запрос в thread для неблокирующего выполнения
            def _make_request():
                return requests.post(
                    self.api_url,
                    headers=headers,
                    json=payload,
                    timeout=10,
                    proxies={"http": None, "https": None}
                )
            
            response = await asyncio.to_thread(_make_request)
            
            if response.status_code != 200:
                logger.error(f"Ошибка YandexGPT API при проверке синонимов: {response.status_code}")
                return False
            
            data = response.json()
            answer = data['result']['alternatives'][0]['message']['text'].strip().lower()
            
            # Проверяем ответ
            is_synonym = answer.startswith('да') or answer == 'yes'
            
            # ОПТИМИЗАЦИЯ: Сохраняем в кэш
            self._synonym_check_cache[cache_key] = is_synonym
            # Ограничиваем размер кэша (оставляем последние 200 записей)
            if len(self._synonym_check_cache) > 200:
                # Удаляем самые старые записи (простая стратегия - удаляем первые 40)
                keys_to_remove = list(self._synonym_check_cache.keys())[:40]
                for key in keys_to_remove:
                    del self._synonym_check_cache[key]
            
            return is_synonym
            
        except Exception as e:
            logger.error(f"Ошибка при проверке синонимов через LLM: {e}")
            return False
    
    def needs_clarification(self, extracted_fields: Dict[str, str]) -> bool:
        """Определить, нужны ли уточнения"""
        # Если есть повод, но нет названия и категории
        if extracted_fields.get('occasion') and not extracted_fields.get('name') and not extracted_fields.get('category'):
            return True
        
        # Если есть помещение, но нет названия
        if extracted_fields.get('room') and not extracted_fields.get('name') and not extracted_fields.get('category'):
            return True
        
        return False
    
    def generate_clarification_question(self, extracted_fields: Dict[str, str]) -> Optional[str]:
        """Сгенерировать уточняющий вопрос"""
        if extracted_fields.get('occasion') and not extracted_fields.get('name'):
            if not extracted_fields.get('category'):
                return "Какой тип товара Вас интересует? Посуда, текстиль или декор?"
            else:
                return f"Что именно из категории '{extracted_fields['category']}' вам подходит?"
        
        if extracted_fields.get('room') and not extracted_fields.get('name'):
            return f"Что именно для '{extracted_fields['room']}' вам нужно?"
        
        return None
    
    def generate_query_clarification_question(self, extracted_fields: Dict[str, str]) -> Optional[str]:
        """Сгенерировать вопрос для уточнения запроса (когда нет name и category)"""
        # Проверяем наличие других полей, которые могут помочь сформулировать вопрос
        occasion = extracted_fields.get('occasion', '').strip()
        room = extracted_fields.get('room', '').strip()
        purpose = extracted_fields.get('purpose', '').strip()
        
        if occasion:
            return f"Какой товар вы хотите выбрать для {occasion}? Например, посуда, текстиль или декор?"
        elif room:
            return f"Какой товар для {room} вас интересует? Уточните, пожалуйста, тип товара или конкретное наименование."
        elif purpose:
            return f"Какой товар для {purpose} вам нужен? Укажите, пожалуйста, наименование или категорию товара."
        else:
            return "Уточните, пожалуйста, какой товар вас интересует? Например, назовите конкретное наименование (кружка, пижама, поднос) или категорию (посуда, текстиль, декор)."
    
    def generate_characteristics_clarification_question(self, extracted_fields: Dict[str, str]) -> Optional[str]:
        """Сгенерировать вопрос для уточнения характеристик (когда есть name/category, но нет характеристик)"""
        name = extracted_fields.get('name', '').strip()
        category = extracted_fields.get('category', '').strip()
        
        item_name = name or category or "товар"
        
        # Формируем вопрос с предложением указать характеристики
        question_parts = []
        question_parts.append(f"Для более точного подбора {item_name}, уточните, пожалуйста:")
        
        # Предлагаем конкретные характеристики в зависимости от типа товара
        if 'посуда' in category.lower() or any(word in name.lower() for word in ['кружка', 'бокал', 'тарелка', 'чашка', 'сервиз', 'набор']):
            question_parts.append("- Материал (фарфор, стекло, керамика и т.д.)")
            question_parts.append("- Цвет")
            question_parts.append("- Размер или объем")
            question_parts.append("- Назначение (для сервировки, подарок и т.д.)")
        elif 'текстиль' in category.lower() or any(word in name.lower() for word in ['пижама', 'халат', 'постельное', 'белье', 'полотенце']):
            question_parts.append("- Материал (хлопок, лен, сатин и т.д.)")
            question_parts.append("- Цвет")
            question_parts.append("- Размер (если применимо)")
            question_parts.append("- Назначение (подарок, для себя и т.д.)")
        else:
            question_parts.append("- Материал")
            question_parts.append("- Цвет")
            question_parts.append("- Размер")
            question_parts.append("- Дополнительные пожелания (стиль, назначение и т.д.)")
        
        return "\n".join(question_parts)
    
    def generate_post_search_clarification_question(self, extracted_fields: Dict[str, str]) -> str:
        """Сгенерировать вопрос для уточнения характеристик после результата поиска"""
        name = extracted_fields.get('name', '').strip()
        category = extracted_fields.get('category', '').strip()
        
        item_name = name or category or "товар"
        
        return (f"Для более точного подбора {item_name}, уточните, пожалуйста, характеристики и любую дополнительную информацию. "
                f"Например, цвет, материал, размер, стиль, назначение или другие детали, которые важны для вас.")
    
    def generate_name_confirmation_message(self, extracted_fields: Dict[str, str]) -> str:
        """Сгенерировать сообщение подтверждения с перечнем распознанных полей когда распознан name"""
        filled_fields = {k: v for k, v in extracted_fields.items() if v and v.strip()}
        
        if not filled_fields:
            return "Вы ищите товар. Желаете что-то изменить или добавить в описании товара?"
        
        # Формируем список полей для отображения
        field_names = {
            'name': 'Наименование',
            'category': 'Категория',
            'material': 'Материал',
            'color': 'Цвет',
            'size': 'Размер',
            'purpose': 'Назначение',
            'style': 'Стиль',
            'room': 'Помещение',
            'collection': 'Коллекция',
            'occasion': 'Повод',
            'quantity': 'Количество',
            'design_details': 'Детали дизайна',
            'features': 'Особенности'
        }
        
        # Формируем список распознанных полей
        fields_list = []
        for key, display_name in field_names.items():
            if key in filled_fields:
                value = filled_fields[key]
                fields_list.append(f"{display_name}: {value}")
        
        fields_text = ", ".join(fields_list)
        
        return f"Вы ищите ({fields_text}) - желаете что-то изменить или добавить в описании товара?"
    
    def is_new_query(self, query: str, extracted: Dict[str, str], context: Optional[DialogContext]) -> Tuple[bool, str]:
        """Определить, является ли запрос новым или уточнением предыдущего
        
        Returns:
            tuple: (is_new_query: bool, reason: str) - результат и причина
        """
        if not context or not context.extracted_fields:
            return True, "Нет предыдущего контекста"  # Если контекста нет - это новый запрос
        
        query_lower = query.lower().strip()
        
        # Эвристика 1: Ключевые слова начала нового запроса
        new_query_markers = [
            "ищу", "хочу", "найди", "найти", "покажи", "покажите",
            "нужен", "нужна", "нужно", "нужны",
            "ищем", "ищут",
            "искать", "искал", "искала",
            "хочу купить", "хочу приобрести", "нужно купить"
        ]
        
        # Проверяем первые слова запроса (до 3 слов для фраз типа "хочу купить")
        first_words = " ".join(query_lower.split()[:3])
        has_new_query_marker = any(marker in first_words for marker in new_query_markers)
        
        # Эвристика 2: Извлечено новое имя товара, которое отличается от текущего
        current_name = context.extracted_fields.get('name', '').lower().strip()
        new_name = extracted.get('name', '').lower().strip()
        name_changed = new_name and new_name != current_name and current_name
        
        # Эвристика 3: Извлечен новый повод/событие, которое отличается от текущего
        current_occasion = context.extracted_fields.get('occasion', '').lower().strip()
        new_occasion = extracted.get('occasion', '').lower().strip()
        occasion_changed = new_occasion and new_occasion != current_occasion and current_occasion
        
        # Эвристика 4: Извлечена новая категория, которая отличается от текущей И текущий запрос не содержит названия текущего товара
        current_category = context.extracted_fields.get('category', '').lower().strip()
        new_category = extracted.get('category', '').lower().strip()
        category_changed = new_category and new_category != current_category and current_category
        
        # Эвристика 5: Запрос содержит много новой информации (много полей заполнено, которых не было в контексте)
        new_fields_count = sum(1 for k, v in extracted.items() if v and v.strip() and not context.extracted_fields.get(k))
        many_new_fields = new_fields_count >= 3
        
        # Эвристика 6: Если есть новое имя И оно не упоминается в контексте запроса (не является уточнением)
        if name_changed:
            # Проверяем, не является ли новое имя просто уточнением текущего
            # Например, если было "халат", а стало "банный халат" - это уточнение, а не новый запрос
            if current_name and current_name in new_name:
                name_changed = False  # Это уточнение, а не новый товар
        
        # Проверка: если запрос содержит название текущего товара - это скорее уточнение
        contains_current_name = current_name and current_name in query_lower
        
        # Комбинированная логика:
        # Если есть маркер нового запроса И (изменилось имя ИЛИ изменился повод ИЛИ много новых полей) 
        # И запрос НЕ содержит названия текущего товара
        if has_new_query_marker and (name_changed or occasion_changed or many_new_fields) and not contains_current_name:
            reason_parts = []
            if name_changed:
                reason_parts.append(f"изменилось имя товара ({current_name} → {new_name})")
            if occasion_changed:
                reason_parts.append(f"изменился повод ({current_occasion} → {new_occasion})")
            if many_new_fields:
                reason_parts.append(f"много новых полей ({new_fields_count})")
            return True, f"Маркер нового запроса + ({', '.join(reason_parts)})"
        
        # Если изменилось имя товара (и это не уточнение) И есть маркер нового запроса
        if name_changed and has_new_query_marker and not contains_current_name:
            return True, f"Маркер нового запроса + изменилось имя товара ({current_name} → {new_name})"
        
        # Если изменился повод/событие И есть маркер нового запроса
        if occasion_changed and has_new_query_marker and not contains_current_name:
            return True, f"Маркер нового запроса + изменился повод ({current_occasion} → {new_occasion})"
        
        # Если изменилась категория И текущий запрос не содержит названия текущего товара
        if category_changed and current_name and current_name not in query_lower:
            return True, f"Изменилась категория ({current_category} → {new_category}) и нет упоминания текущего товара"
        
        # Если очень много новых полей (>= 4) - скорее всего новый запрос
        if many_new_fields and new_fields_count >= 4 and not contains_current_name:
            return True, f"Очень много новых полей ({new_fields_count})"
        
        # По умолчанию считаем уточнением
        if contains_current_name:
            return False, f"Запрос содержит название текущего товара '{current_name}'"
        else:
            return False, "Не обнаружено признаков нового запроса (считаем уточнением)"


class DialogTester:
    """Тестер диалогового извлечения с классификацией"""
    
    def __init__(self):
        self.classifier = QueryClassifier()
        self.extractor = CharacteristicsExtractor()
        self.intent_analyzer = QueryIntentAnalyzer()
        self.contextual_analyzer = ContextualIntentAnalyzer()  # Новый контекстный анализатор
        self.clarification_analyzer = ClarificationAnalyzer()
        
        # ОПТИМИЗАЦИЯ: Переиспользование MySQL соединения
        self._db_connection = None
        self.question_generator = ClarificationQuestionGenerator()
        self.confirmation_generator = CharacteristicsConfirmationGenerator()
        self.context = DialogContext()
        self.last_clarification_confidence = None  # Для тестов
        self.last_intent_analysis_confidence = None  # Для тестов (confidence для is_new_query)
        self.last_is_new_query = None  # Для тестов
        self.last_contextual_analysis = None  # Для тестов (результат контекстного анализа)
        
        # Для сохранения последних результатов поиска
        self._last_search_results = None
        self._last_user_query = None
        
        # Кэшируем экземпляр поисковика для переиспользования
        self._searcher = None
    
    def _get_mode_message(self, intent: str) -> str:
        """Получить сообщение о режиме"""
        messages = {
            "navigate": "Режим: Навигация по сайту\n"
                       "(Пользователь хочет перейти в определенный раздел сайта)",
            
            "list_sections": "Режим: Список разделов сайта\n"
                            "(Пользователь запрашивает структуру/меню сайта)",
            
            "text_only": "Режим: Текстовый ответ\n"
                        "(Общий диалог, приветствие или вопрос без поиска товаров)"
        }
        return messages.get(intent, f"Режим: {intent}")
    
    # ОПТИМИЗАЦИЯ: Кэш промпта на уровне класса (загружается один раз)
    _base_prompt_cache = None
    
    async def _generate_text_response(self, user_message: str) -> Optional[str]:
        """Сгенерировать текстовый ответ через LLM для text_only запросов
        
        Args:
            user_message: Сообщение пользователя
            
        Returns:
            Текстовый ответ от LLM или None при ошибке
        """
        api_key = os.getenv('YANDEX_GPT_API_KEY')
        folder_id = os.getenv('YANDEX_GPT_FOLDER_ID')
        api_url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
        
        if not api_key or not folder_id:
            logger.warning("API ключи не установлены для генерации текстового ответа")
            return None
        
        # Загружаем base_prompt (кэшируем на уровне класса)
        if DialogTester._base_prompt_cache is None:
            # Пытаемся загрузить из backend/app/services/prompts/base_prompt.yml
            prompt_paths = [
                Path(__file__).parent.parent.parent.parent / 'backend' / 'app' / 'services' / 'prompts' / 'base_prompt.yml',
                Path(__file__).parent.parent / 'prompts' / 'base_prompt.txt',  # Fallback
            ]
            
            base_prompt_content = None
            for prompt_path in prompt_paths:
                if prompt_path.exists():
                    try:
                        if prompt_path.suffix == '.yml':
                            # Парсим YAML
                            try:
                                import yaml
                                with open(prompt_path, 'r', encoding='utf-8') as f:
                                    yaml_data = yaml.safe_load(f)
                                    base_prompt_content = yaml_data.get('base_prompt', {}).get('content', '')
                            except ImportError:
                                # Если yaml не установлен - пытаемся парсить вручную (простой случай)
                                logger.warning("yaml не установлен, используем fallback промпт")
                                base_prompt_content = None
                        else:
                            # Текстовый файл
                            with open(prompt_path, 'r', encoding='utf-8') as f:
                                base_prompt_content = f.read()
                        if base_prompt_content:
                            break
                    except Exception as e:
                        logger.warning(f"Ошибка загрузки промпта из {prompt_path}: {e}")
                        continue
            
            if not base_prompt_content:
                # Fallback: создаем базовый промпт
                base_prompt_content = """Вы — ИИ-помощник для сайта электронной коммерции товаров для дома магазина "Культура Дома".
Основные функции ИИ-помощника:
- помощь с поиском товаров
- помощь в навигации по сайту
Всегда отвечайте вежливо, максимально кратко (без потери смысла) и по делу.
Если требуются уточнения, то задавайте вопросы пользователю.
Если не уверены в ответе, не придумывайте ответы.
При обращении к пользователю используйте только "Вы".
При этом формы обращения и местоимения, относящиеся к пользователю (например, "Вы", "Ваш", "Вас" и т.д.),
должны писаться с заглавной буквы.

Отвечайте на вопрос пользователя кратко и по делу. Если вопрос о наличии товаров, укажите, что они есть в каталоге и предложите помощь с поиском."""
            
            DialogTester._base_prompt_cache = base_prompt_content
        
        base_prompt = DialogTester._base_prompt_cache
        
        # Формируем историю диалога из контекста
        messages = [{"role": "system", "content": base_prompt}]
        
        # Добавляем последние сообщения из истории диалога (до 5 последних)
        if self.context.conversation_history:
            recent_history = self.context.conversation_history[-5:]  # Последние 5 сообщений
            for entry in recent_history:
                if entry.get("type") == "user":
                    messages.append({"role": "user", "content": entry.get("message", "")})
                elif entry.get("type") == "system":
                    # Пропускаем системные сообщения для краткости
                    pass
        
        # Добавляем текущее сообщение пользователя
        messages.append({"role": "user", "content": user_message})
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "modelUri": f"gpt://{folder_id}/yandexgpt/latest",
            "completionOptions": {
                "stream": False,
                "temperature": 0.2,  # Низкая температура для стабильности
                "maxTokens": 500  # Ограничиваем длину ответа
            },
            "messages": messages
        }
        
        try:
            # ОПТИМИЗАЦИЯ: Оборачиваем синхронный HTTP запрос в thread для неблокирующего выполнения
            def _make_request():
                return requests.post(
                    api_url,
                    headers=headers,
                    json=payload,
                    timeout=15,
                    proxies={"http": None, "https": None}
                )
            
            response = await asyncio.to_thread(_make_request)
            
            if response.status_code != 200:
                logger.error(f"Ошибка YandexGPT API при генерации текстового ответа: {response.status_code}")
                return None
            
            data = response.json()
            response_text = data['result']['alternatives'][0]['message']['text'].strip()
            
            # Парсим JSON, если ответ в формате JSON (как в base_prompt)
            try:
                # Пытаемся найти JSON в ответе
                json_start = response_text.find('{')
                json_end = response_text.rfind('}') + 1
                if json_start >= 0 and json_end > json_start:
                    json_text = response_text[json_start:json_end]
                    parsed = json.loads(json_text)
                    # Извлекаем text из JSON
                    if isinstance(parsed, dict) and parsed.get("text"):
                        return parsed["text"]
            except (json.JSONDecodeError, KeyError):
                # Если не JSON или нет поля text - возвращаем весь текст
                pass
            
            return response_text
            
        except Exception as e:
            logger.error(f"Ошибка при генерации текстового ответа: {e}")
            return None
    
    def _format_extracted_fields(self, fields: Dict[str, str]) -> str:
        """Форматировать извлеченные поля для вывода"""
        filled = {k: v for k, v in fields.items() if v and v.strip()}
        if not filled:
            return "  (нет извлеченных полей)"
        
        lines = []
        for key, value in filled.items():
            lines.append(f"  - {key}: {value}")
        return "\n".join(lines)
    
    def _format_confirmation_message(self, extracted_fields: Dict[str, str]) -> str:
        """Форматировать базовое сообщение для подтверждения характеристик"""
        filled = {k: v for k, v in extracted_fields.items() if v and v.strip() and not k.startswith('exclude_')}
        if not filled:
            return "Я подготовил для вас поиск. Правильно ли я описал ваши требования? Хотите ли вы что-то изменить или добавить?"
        
        # Маппинг полей на читаемые названия
        field_names = {
            "name": "Товар",
            "category": "Категория",
            "purpose": "Назначение",
            "occasion": "Событие",
            "room": "Помещение",
            "color": "Цвет",
            "material": "Материал",
            "size": "Размер",
            "style": "Стиль",
            "collection": "Коллекция",
            "quantity": "Количество",
            "design_details": "Детали дизайна",
            "features": "Особенности",
        }
        
        lines = ["Я подготовил для вас поиск с такими характеристиками:\n"]
        for key, value in filled.items():
            field_name = field_names.get(key, key)
            lines.append(f"{field_name}: {value}")
        
        lines.append("\nПравильно ли я описал ваши требования? Хотите ли вы что-то изменить или добавить?")
        return "\n".join(lines)
    
    def mark_search_completed(self):
        """Отметить, что поиск завершен (для предложения уточнить характеристики после результата)"""
        self.context.search_completed = True
        print(f"\n[Система] ✅ Поиск завершен, следующий запрос предложит уточнить характеристики")
    
    def _get_db_connection(self):
        """Получить подключение к MySQL (с переиспользованием существующего соединения)"""
        # ОПТИМИЗАЦИЯ: Проверяем существующее соединение перед созданием нового
        if self._db_connection:
            try:
                # Проверяем, что соединение еще активно
                self._db_connection.ping(reconnect=False)
                return self._db_connection
            except Exception:
                # Соединение разорвано, закрываем и создаем новое
                try:
                    self._db_connection.close()
                except:
                    pass
                self._db_connection = None
        
        try:
            self._db_connection = pymysql.connect(
                host=os.getenv('DB_HOST', 'localhost'),
                port=int(os.getenv('DB_PORT', 3306)),
                user=os.getenv('DB_USER', 'root'),
                password=os.getenv('DB_PASSWORD', 'kultura_password'),
                database=os.getenv('DB_NAME', 'kultura'),
                charset='utf8mb4',
                cursorclass=DictCursor
            )
            return self._db_connection
        except Exception as e:
            logger.error(f"Ошибка подключения к MySQL: {e}")
            return None
    
    def get_products_missing_data_batch(self, product_ids: List[int]) -> Dict[int, Dict[str, Any]]:
        """
        Получить только недостающие данные из MySQL (short, text, price, url)
        Остальные данные уже есть в результатах поиска
        """
        if not product_ids:
            return {}
        
        conn = self._get_db_connection()
        if not conn:
            logger.warning("MySQL недоступен, пропускаем получение short/text/price/url")
            return {}
        
        try:
            cursor = conn.cursor()
            
            # Формируем IN запрос
            placeholders = ','.join(['%s'] * len(product_ids))
            query = f"""
            SELECT 
                c.id,
                c.short,
                c.text,
                c.price,
                c.url
            FROM catalog c
            WHERE c.id IN ({placeholders})
            """
            
            cursor.execute(query, product_ids)
            results = cursor.fetchall()
            
            cursor.close()
            # ОПТИМИЗАЦИЯ: Не закрываем соединение, переиспользуем его
            # conn.close()  # Убрано для переиспользования соединения
            
            # Преобразуем в словарь
            products_dict = {}
            for result in results:
                product_id = result.get('id')
                if product_id:
                    products_dict[product_id] = {
                        'short': result.get('short', ''),
                        'text': result.get('text', ''),
                        'price': result.get('price'),
                        'url': result.get('url', '')
                    }
            
            return products_dict
            
        except Exception as e:
            logger.error(f"Ошибка получения данных товаров из MySQL: {e}")
            if conn:
                try:
                    conn.close()
                except:
                    pass
            return {}
    
    def _get_searcher(self):
        """
        Получить экземпляр поисковика (с кэшированием для переиспользования)
        
        Returns:
            Экземпляр FullCharacteristicsHybridSearch
        """
        if self._searcher is None:
            from scripts.yandexgpt.search.search_products_full_characteristics_hybrid import FullCharacteristicsHybridSearch
            self._searcher = FullCharacteristicsHybridSearch()
        return self._searcher
    
    async def perform_search(self, extracted_fields: Dict[str, str], limit: int = 5) -> Optional[Dict[str, Any]]:
        """
        Выполнить поиск товаров по извлеченным характеристикам
        
        Args:
            extracted_fields: Словарь с извлеченными полями
            limit: Количество результатов поиска
            
        Returns:
            Результаты поиска в формате FullCharacteristicsHybridSearch
        """
        try:
            # Используем кэшированный экземпляр поисковика
            searcher = self._get_searcher()
            
            # Выполняем поиск с передачей external_characteristics
            search_results = await searcher.search(
                user_query="",  # Не используется, т.к. передаем external_characteristics
                limit=limit,
                external_characteristics=extracted_fields
            )
            
            return search_results
            
        except Exception as e:
            logger.error(f"Ошибка при выполнении поиска: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    async def format_search_results_for_file(
        self, 
        user_query: str,
        extracted_fields: Dict[str, str],
        search_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Форматировать результаты поиска для сохранения в файл
        
        Args:
            user_query: Исходный запрос пользователя
            extracted_fields: Извлеченные характеристики
            search_results: Результаты поиска от FullCharacteristicsHybridSearch
            
        Returns:
            Структурированный словарь для JSON
        """
        # Получаем product_id из результатов
        product_ids = []
        for item in search_results.get('results', []):
            payload = item.get('payload', {})
            product_id = payload.get('product_id')
            if product_id:
                product_ids.append(product_id)
        
        # Получаем ТОЛЬКО недостающие данные из БД (short, text, price, url)
        products_db_data = self.get_products_missing_data_batch(product_ids)
        
        # Загружаем характеристики из extracted_characteristics
        try:
            # Используем кэшированный экземпляр поисковика
            searcher = self._get_searcher()
            characteristics_cache = searcher.load_extracted_characteristics()
        except Exception as e:
            logger.warning(f"Не удалось загрузить характеристики: {e}")
            characteristics_cache = {}
        
        # Формируем структурированный результат
        formatted_products = []
        
        for item in search_results.get('results', []):
            payload = item.get('payload', {})
            product_id = payload.get('product_id')
            
            if not product_id:
                continue
            
            # Получаем недостающие данные из БД
            db_data = products_db_data.get(product_id, {})
            
            # Получаем характеристики из extracted_characteristics
            product_characteristics = characteristics_cache.get(product_id, {})
            
            # Формируем запись товара
            product_entry = {
                # Основные данные (из payload результатов поиска)
                "product_id": product_id,
                "product_name": payload.get('product_name', ''),
                "category_name": payload.get('category_name', ''),
                
                # Недостающие данные из БД
                "product_short": db_data.get('short', ''),
                "product_text": db_data.get('text', ''),
                "product_price": db_data.get('price'),
                "product_url": db_data.get('url', ''),
                
                # Характеристики (из payload или extracted_characteristics)
                "characteristics": {
                    "material": payload.get('material') or product_characteristics.get('material', ''),
                    "color": payload.get('color') or product_characteristics.get('color', ''),
                    "size": payload.get('size') or product_characteristics.get('size', ''),
                    "purpose": product_characteristics.get('purpose', ''),
                    "style": product_characteristics.get('style', ''),
                    "room": product_characteristics.get('room', ''),
                    "occasion": product_characteristics.get('occasion', ''),
                    "design_details": product_characteristics.get('design_details', ''),
                    "features": product_characteristics.get('features', ''),
                    "collection": product_characteristics.get('collection', ''),
                    "quantity": product_characteristics.get('quantity', '')
                },
                
                # Метрики поиска
                "search_metrics": {
                    "combined_score": item.get('score', 0.0),
                    "vector_score": item.get('vector_score', 0.0),
                    "bm25_score": item.get('bm25_score', 0.0),
                    "semantic_similarity": item.get('semantic_similarity'),
                    "used_fallback": item.get('used_fallback', False),
                    "fallback_level": item.get('fallback_level')
                }
            }
            
            formatted_products.append(product_entry)
        
        # Формируем итоговую структуру
        result = {
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "user_query": user_query,
                "extracted_characteristics": extracted_fields,
                "structured_query": search_results.get('structured_query', ''),
                "selected_collection": search_results.get('selected_collection', ''),
                "search_time": search_results.get('search_time', 0.0),
                "results_count": search_results.get('results_count', 0),
                "vector_weight": search_results.get('vector_weight', 0.7),
                "bm25_weight": search_results.get('bm25_weight', 0.3)
            },
            "products": formatted_products
        }
        
        return result
    
    def format_search_results_for_terminal(self, search_results: Dict[str, Any]) -> str:
        """Форматировать результаты поиска для вывода в терминал"""
        lines = []
        lines.append("\n" + "="*80)
        lines.append("🔍 РЕЗУЛЬТАТЫ ПОИСКА ТОВАРОВ")
        lines.append("="*80)
        
        if search_results['results_count'] == 0:
            lines.append("❌ Товары не найдены")
            lines.append("   Попробуйте уточнить характеристики или изменить запрос")
            lines.append("="*80)
            return "\n".join(lines)
        
        lines.append(f"\n📊 Найдено товаров: {search_results['results_count']}")
        lines.append(f"📦 Коллекция: {search_results.get('selected_collection', 'unknown')}")
        lines.append(f"⏱️  Время поиска: {search_results['search_time']:.3f}с")
        
        lines.append("\n" + "-"*80)
        lines.append("ТОВАРЫ:")
        lines.append("-"*80)
        
        for i, item in enumerate(search_results.get('results', [])[:5], 1):
            payload = item.get('payload', {})
            lines.append(f"\n[{i}] {payload.get('product_name', 'N/A')}")
            lines.append(f"    🆔 ID: {payload.get('product_id', 'N/A')}")
            
            if payload.get('category_name'):
                lines.append(f"    📂 Категория: {payload.get('category_name')}")
            if payload.get('material'):
                lines.append(f"    🪵 Материал: {payload.get('material')}")
            if payload.get('color'):
                lines.append(f"    🎨 Цвет: {payload.get('color')}")
            if payload.get('size'):
                lines.append(f"    📏 Размер: {payload.get('size')}")
            
            score = item.get('score', 0.0)
            vector_score = item.get('vector_score', 0.0)
            bm25_score = item.get('bm25_score', 0.0)
            lines.append(f"    ⭐ Релевантность: {score:.4f} (вектор: {vector_score:.4f}, BM25: {bm25_score:.4f})")
        
        lines.append("\n" + "="*80)
        lines.append("💡 После просмотра результатов вы можете:")
        lines.append("   - Продолжить уточнение характеристик (введите ответ)")
        lines.append("   - Выполнить новый поиск (Tab или 'search')")
        lines.append("   - Начать новый запрос")
        lines.append("="*80)
        
        return "\n".join(lines)
    
    async def save_search_results_to_file_async(
        self,
        user_query: str,
        extracted_fields: Dict[str, str],
        search_results: Dict[str, Any],
        output_file: Optional[str] = None,
        append: bool = False
    ) -> str:
        """
        Сохранить результаты поиска в файл (асинхронная версия)
        
        Args:
            user_query: Исходный запрос пользователя
            extracted_fields: Извлеченные характеристики
            search_results: Результаты поиска
            output_file: Путь к файлу (если None, генерируется автоматически)
            append: Добавлять к существующему файлу (для пакетного режима)
            
        Returns:
            Путь к сохраненному файлу
        """
        # Форматируем результаты
        formatted_data = await self.format_search_results_for_file(
            user_query, extracted_fields, search_results
        )
        
        # Определяем путь к файлу
        if output_file:
            output_path = Path(output_file)
        else:
            # Автоматическое имя файла
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            results_dir = Path("scripts/results")
            results_dir.mkdir(exist_ok=True)
            output_path = results_dir / f"search_results_{timestamp}.json"
        
        # Сохраняем
        if append and output_path.exists():
            # Читаем существующий файл
            try:
                with open(output_path, 'r', encoding='utf-8') as f:
                    existing_data = json.load(f)
                
                # Если это массив - добавляем, иначе создаем массив
                if isinstance(existing_data, list):
                    existing_data.append(formatted_data)
                else:
                    existing_data = [existing_data, formatted_data]
                
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(existing_data, f, ensure_ascii=False, indent=2)
            except Exception as e:
                # Если не удалось прочитать существующий файл, создаем новый
                logger.warning(f"Не удалось прочитать существующий файл, создаю новый: {e}")
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump([formatted_data], f, ensure_ascii=False, indent=2)
        elif append:
            # Файл не существует, но нужен append - создаем массив с одним элементом
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump([formatted_data], f, ensure_ascii=False, indent=2)
        else:
            # Новый файл или перезапись
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(formatted_data, f, ensure_ascii=False, indent=2)
        
        return str(output_path)
    
    def save_search_results_to_file(
        self,
        user_query: str,
        extracted_fields: Dict[str, str],
        search_results: Dict[str, Any],
        output_file: Optional[str] = None,
        append: bool = False
    ) -> str:
        """
        Сохранить результаты поиска в файл (синхронная обертка)
        
        Args:
            user_query: Исходный запрос пользователя
            extracted_fields: Извлеченные характеристики
            search_results: Результаты поиска
            output_file: Путь к файлу (если None, генерируется автоматически)
            append: Добавлять к существующему файлу (для пакетного режима)
            
        Returns:
            Путь к сохраненному файлу
        """
        # Используем асинхронную версию через asyncio.run
        # Это безопасно, т.к. вызывается из синхронного контекста
        return asyncio.run(
            self.save_search_results_to_file_async(
                user_query, extracted_fields, search_results, output_file, append
            )
        )
    
    async def _process_clarification_response(self, user_response: str) -> Dict[str, Any]:
        """Обработать ответ пользователя на уточняющий вопрос или подтверждение характеристик"""
        print(f"\n[ЗАПРОС КЛИЕНТА] Дословный текст: '{user_response}'")
        pending = self.context.pending_clarification
        if not pending:
            return await self.process_message(user_response)
        
        # A13: Проверка маркеров полной смены запроса во всех обработчиках ответов
        response_lower = user_response.lower()
        full_reset_markers = ['нет, забыл', 'нет забыл', 'ошибся', 'не то', 'не это', 'неправильно', 
                            'не то что нужно', 'не то, что нужно', 'забыл', 'не то имел в виду']
        has_full_reset = any(marker in response_lower for marker in full_reset_markers)
        
        # ОПТИМИЗАЦИЯ: Проверка маркеров нового запроса (если пользователь после поиска пишет новый запрос)
        new_query_markers = [
            "ищу", "хочу", "найди", "найти", "покажи", "покажите",
            "нужен", "нужна", "нужно", "нужны",
            "ищем", "ищут", "искать", "искал", "искала",
            "хочу купить", "хочу приобрести", "нужно купить",
            "еще ", "еще хочу", "еще нужен", "также ", "а также", "плюс ", "и еще ",
            "другой товар", "что-то другое"
        ]
        first_words = " ".join(response_lower.split()[:3])
        has_new_query_marker = any(marker in first_words or marker in response_lower for marker in new_query_markers)
        
        if has_full_reset or has_new_query_marker:
            # Полная смена запроса или новый запрос - очищаем контекст и извлекаем новые поля
            if has_full_reset:
                print(f"\n[Обработка ответа] 🔄 Обнаружен маркер полной смены запроса → полная очистка контекста")
            else:
                print(f"\n[Обработка ответа] 🔄 Обнаружен новый запрос в ответе на уточнение → очистка контекста")
            self.context.clear()
            self.context.pending_clarification = None
            self.context.search_completed = False
            # Обрабатываем как новый запрос (контекст очищен, извлечение новых полей)
            return await self.process_message(user_response)
        
        pending_type = pending.get('type', 'clarification')
        clarification_type = pending.get('clarification_type', '')
        question_type = pending.get('question_type', 'product_clarification')
        
        # Обработка подтверждения с перечнем полей (когда распознан name)
        if pending_type == 'name_confirmation' or question_type == 'name_confirmation':
            return await self._process_name_confirmation_response(user_response, pending)
        
        # Обработка подтверждения характеристик
        if pending_type == 'characteristics_confirmation':
            return await self._process_confirmation_response(user_response, pending)
        
        # Обработка уточнения о новом товаре или уточнении
        if pending_type == 'new_query_clarification':
            print(f"\n[ЗАПРОС КЛИЕНТА] Дословный текст: '{user_response}'")
            print(f"[Обработка ответа] 📋 Обработка ответа на вопрос о новом товаре/уточнении")
            print(f"[Обработка ответа] 📋 Ответ пользователя: '{user_response}'")
            
            response_lower = normalize_text(user_response)
            
            # Определяем намерение пользователя
            new_query_responses = ['новый', 'новый товар', 'другой товар', 'да, новый', 'новое', 'другое']
            clarification_responses = ['уточняю', 'уточняю предыдущий', 'уточнение', 'нет, уточняю', 
                                      'дополняю', 'продолжаю', 'это уточнение', 'да, уточняю']
            
            is_new_query = any(resp in response_lower for resp in new_query_responses)
            is_clarification = any(resp in response_lower for resp in clarification_responses)
            
            # Очищаем pending
            self.context.pending_clarification = None
            
            if is_new_query:
                # Пользователь подтвердил, что это новый товар - очищаем контекст
                print(f"\n[Контекст] ✅ Пользователь подтвердил: НОВЫЙ товар → очистка контекста")
                self.context.clear()
                # Обрабатываем как новый запрос
                return await self.process_message(user_response)
            elif is_clarification:
                # Пользователь подтвердил, что это уточнение - сохраняем контекст
                print(f"\n[Контекст] ✅ Пользователь подтвердил: УТОЧНЕНИЕ → сохраняем контекст")
                # Обрабатываем как уточнение с сохранением контекста
                return await self.process_message(user_response)
            else:
                # Неясный ответ - пробуем извлечь и определить по контексту
                print(f"\n[Контекст] ❓ Неясный ответ → пробуем определить автоматически")
                # Обрабатываем как обычный запрос, система сама определит
                return await self.process_message(user_response)
        
        # Обработка уточнения запроса (когда нет name/category)
        if clarification_type == 'query_clarification' or question_type == 'query_clarification':
            print(f"\n[ЗАПРОС КЛИЕНТА] Дословный текст: '{user_response}'")
            print(f"[Обработка ответа] 📋 Обработка ответа на уточнение запроса (name/category)")
            print(f"[Обработка ответа] 📋 Ответ пользователя: '{user_response}'")
            # Очищаем pending и обрабатываем ответ как новый запрос или уточнение
            self.context.pending_clarification = None
            # Обрабатываем ответ пользователя, который должен содержать name или category
            return await self.process_message(user_response)
        
        # Обработка уточнения характеристик (когда есть name/category, но нет характеристик)
        if clarification_type == 'characteristics_clarification' or question_type == 'characteristics_clarification' or question_type == 'field_clarification':
            print(f"\n[ЗАПРОС КЛИЕНТА] Дословный текст: '{user_response}'")
            print(f"[Обработка ответа] 📋 Обработка ответа на уточнение характеристик")
            print(f"[Обработка ответа] 📋 Ответ пользователя: '{user_response}'")
            
            # A12: Улучшенная обработка коротких ответов с маркерами характеристик
            response_lower_norm = normalize_text(user_response)
            word_count = len(response_lower_norm.split())
            
            # A12: Маркеры характеристик (цвет, размер, материал и т.д.)
            characteristic_markers = ['белый', 'белая', 'белое', 'белые', 'красный', 'красная', 'красное', 'красные',
                                     'синий', 'синяя', 'синее', 'синие', 'черный', 'черная', 'черное', 'черные',
                                     'квадратный', 'квадратная', 'квадратное', 'квадратные', 'круглый', 'круглая',
                                     'большой', 'маленький', 'средний', 'дерево', 'металл', 'стекло']
            
            has_characteristic_marker = any(marker in response_lower_norm for marker in characteristic_markers)
            
            # C7, C11: Проверка расплывчатых ответов
            ambiguous_phrases = ['что-то', 'что-нибудь', 'что то', 'что нибудь', 'какой-то', 'какой то']
            is_ambiguous_response = any(phrase in response_lower_norm for phrase in ambiguous_phrases)
            
            # Проверяем, является ли ответ отказом
            rejection_markers = ['нет', 'не', 'не хочу', 'не нужен', 'не нужна', 'не нужно', 
                               'не подходит', 'не то', 'не это', 'неправильно', 'ошибся']
            is_rejection = any(marker in response_lower_norm for marker in rejection_markers)
            
            # C7, C11: Если ответ расплывчатый - обрабатываем как новый запрос (будет задан вопрос)
            if is_ambiguous_response and not is_rejection:
                print(f"[Обработка ответа] ⚠️  Расплывчатый ответ → обрабатываем как новый запрос (будет задан вопрос)")
                self.context.pending_clarification = None
                return await self.process_message(user_response)
            
            # A12: Если ответ короткий (<=2 слова) и содержит маркеры характеристик - обрабатываем как уточнение
            if word_count <= 2 and has_characteristic_marker and not is_rejection:
                print(f"[Обработка ответа] 📝 Короткий ответ с характеристиками → обрабатываем как уточнение")
                # Сохраняем контекст (A12: не теряем контекст при обработке ответов)
                # Очищаем pending и обрабатываем ответ как уточнение характеристик
                self.context.pending_clarification = None
                # Извлекаем характеристики из ответа пользователя с учетом текущего контекста
                extracted = await self.extractor.extract(user_response, self.context)
            else:
                # Очищаем pending и обрабатываем ответ как уточнение характеристик
                self.context.pending_clarification = None
                # Извлекаем характеристики из ответа пользователя с учетом текущего контекста
                extracted = await self.extractor.extract(user_response, self.context)
            
            # Проверяем наличие отрицаний в ответе (с нормализацией)
            normalized_response = normalize_text(user_response)
            has_negation = any(word in normalized_response for word in [
                'не', 'нет', 'не хочу', 'не нужен', 'не нужна', 'не нужно',
                'вместо', 'а ', 'но не', 'кроме', 'исключая', 'только не'
            ])
            
            # Если есть отрицания или пустые поля - удаляем их из контекста
            should_remove_empty = has_negation or any(
                key in extracted and not (extracted[key] and extracted[key].strip()) and key in self.context.extracted_fields
                for key in ['color', 'material', 'size', 'style', 'room', 'purpose', 'collection', 'occasion']
            )
            
            await self.context.update(extracted, remove_empty=should_remove_empty, extractor=self.extractor)
            
            print(f"\n[Извлечение] Извлеченные характеристики из ответа:")
            print(self._format_extracted_fields(extracted))
            print(f"\n[Контекст] 📋 Обновленные характеристики:")
            print(self._format_extracted_fields(self.context.extracted_fields))
            
            # Проверяем, достаточно ли данных для поиска
            if self.context.has_name_or_category():
                # Если есть name/category и характеристики - готовы к поиску или подтверждению
                confirmation_data = await self.confirmation_generator.generate_confirmation(self.context.extracted_fields)
                
                if confirmation_data:
                    confirmation_message = confirmation_data.get('message', '')
                    suggested_options = confirmation_data.get('suggested_options', [])
                    
                    print(f"\n[Система] ✅ Предложение подтверждения характеристик:")
                    print(f"[Система] 💬 {confirmation_message}")
                    if suggested_options:
                        print(f"[Система] 💡 Варианты ответа: {', '.join(suggested_options)}")
                    
                    self.context.pending_clarification = {
                        "type": "characteristics_confirmation",
                        "extracted_fields": self.context.extracted_fields.copy(),
                        "suggested_options": suggested_options
                    }
                    
                    return {
                        "type": "characteristics_confirmation",
                        "message": confirmation_message,
                        "extracted_fields": self.context.extracted_fields.copy(),
                        "suggested_options": suggested_options
                    }
                else:
                    return {
                        "type": "ready_for_search",
                        "extracted_fields": self.context.extracted_fields.copy()
                    }
            else:
                # Если все еще нет name/category - снова просим уточнить запрос
                question = self.extractor.generate_query_clarification_question(self.context.extracted_fields)
                if question:
                    print(f"\n[Система] ⚠️  Все еще нет name/category, уточняем запрос")
                    print(f"[Система] ❓ {question}")
                    self.context.questions_asked.append(question)
                    self.context.pending_clarification = {
                        "original_query": user_response,
                        "original_intent": "search_products",
                        "clarification_type": "query_clarification",
                        "question_type": "query_clarification"
                    }
                    return {
                        "type": "needs_query_clarification",
                        "extracted_fields": self.context.extracted_fields.copy(),
                        "question": question,
                        "message": "Требуется уточнение наименования или категории товара"
                    }
                else:
                    return {
                        "type": "ready_for_search",
                        "extracted_fields": self.context.extracted_fields.copy()
                    }
        
        # Обработка обычных уточняющих вопросов (старая логика для совместимости)
        original_query = pending.get('original_query', '')
        original_intent = pending.get('original_intent', 'text_only')
        is_clarification = pending.get('is_clarification', False)
        
        print(f"[Обработка ответа] 📋 Исходный запрос: '{original_query}'")
        print(f"[Обработка ответа] 📋 Тип вопроса: {question_type}")
        
        # Анализируем ответ пользователя
        response_lower = user_response.lower().strip()
        
        # Простые ответы (да/нет/продолжить)
        positive_responses = ['да', 'да, продолжай', 'продолжи', 'уточнение', 'да, это уточнение', 'к товару']
        negative_responses = ['нет', 'не', 'новый', 'новый запрос', 'другое', 'нет, это новый запрос']
        
        is_positive = any(pos in response_lower for pos in positive_responses)
        is_negative = any(neg in response_lower for neg in negative_responses)
        
        # Если пользователь подтвердил уточнение
        if is_positive or (is_clarification and not is_negative):
            print(f"\n[Обработка ответа] ✅ Пользователь подтвердил уточнение")
            # Очищаем pending_clarification
            self.context.pending_clarification = None
            
            # C10: Если ответ содержит новую информацию (например, "для свадьбы"), 
            # извлекаем из ответа, а не из исходного запроса
            # Проверяем, содержит ли ответ конкретные поводы или характеристики
            response_lower_for_check = user_response.lower().strip()
            has_new_info = any(keyword in response_lower_for_check for keyword in [
                'свадьб', 'день рождения', 'годовщин', 'юбилей', 'именин',
                'бел', 'красн', 'син', 'зелен', 'черн', 'желт',
                'классическ', 'современн', 'минималист', 'посуда', 'текстиль', 'декор'
            ])
            
            # Если ответ содержит новую информацию, извлекаем из него
            query_to_extract = user_response if has_new_info else original_query
            if has_new_info:
                print(f"[Обработка ответа] 💡 Ответ содержит новую информацию → извлекаем из ответа: '{query_to_extract}'")
            
            # Обрабатываем как уточнение
            intent = 'search_products'
            slots = {
                "keywords": query_to_extract.lower().strip(),
                "item_name": None,
                "price_min": None,
                "price_max": None,
                "color": None,
                "limit": None
            }
            
            # Продолжаем обработку как search_products
            print(f"\n[Система] ✅ Режим: Поиск товаров → переход к извлечению характеристик")
            print(f"\n[Извлечение] ⏳ Извлекаю характеристики...")
            extracted = await self.extractor.extract(query_to_extract, self.context)
            
            # C10: Применяем исправление для occasion (если нужно)
            query_lower = query_to_extract.lower().strip()
            specific_occasions_map = {
                'свадьб': 'свадьба',
                'день рождения': 'день рождения',
                'др': 'день рождения',
                'годовщин': 'годовщина',
                'юбилей': 'юбилей',
                'именин': 'именины',
                'торжеств': 'торжество'
            }
            
            detected_occasion = None
            for key, value in specific_occasions_map.items():
                if key in query_lower:
                    detected_occasion = value
                    break
            
            extracted_occasion = extracted.get('occasion', '').strip()
            if detected_occasion and extracted_occasion != detected_occasion:
                print(f"[Обработка ответа] 🔧 Исправление: запрос содержит '{detected_occasion}', но извлечено '{extracted_occasion}' → исправляем на '{detected_occasion}'")
                extracted['occasion'] = detected_occasion
            
            # Обновляем контекст
            await self.context.update(extracted, extractor=self.extractor)
            
            print(f"\n[Извлечение] Извлеченные поля из текущего запроса:")
            print(self._format_extracted_fields(extracted))
            print(f"\n[Контекст] 📋 Накопленные поля (с учетом предыдущего контекста):")
            print(self._format_extracted_fields(self.context.extracted_fields))
            
            # Проверяем, нужны ли уточнения
            needs_clarification = self.extractor.needs_clarification(self.context.extracted_fields)
            
            if needs_clarification:
                question = self.extractor.generate_clarification_question(self.context.extracted_fields)
                if question:
                    print(f"\n[Система] ⚠️  Нужны уточнения")
                    print(f"[Система] ❓ {question}")
                    self.context.questions_asked.append(question)
                    return {
                        "type": "needs_clarification",
                        "extracted_fields": self.context.extracted_fields.copy(),
                        "question": question
                    }
            else:
                print(f"\n[Система] ✅ Достаточно данных для поиска")
                print(f"[Система] 📋 Структурированный запрос для поиска:")
                print(f"  {json.dumps(self.context.extracted_fields, ensure_ascii=False, indent=2)}")
                
                # Генерируем сообщение для подтверждения
                confirmation_data = await self.confirmation_generator.generate_confirmation(self.context.extracted_fields)
                
                if confirmation_data:
                    confirmation_message = confirmation_data.get('message', '')
                    suggested_options = confirmation_data.get('suggested_options', [])
                    
                    print(f"\n[Система] ✅ Предложение подтверждения характеристик:")
                    print(f"[Система] 💬 {confirmation_message}")
                    if suggested_options:
                        print(f"[Система] 💡 Варианты ответа: {', '.join(suggested_options)}")
                    
                    # Сохраняем ожидаемый ответ на подтверждение
                    self.context.pending_clarification = {
                        "type": "characteristics_confirmation",
                        "extracted_fields": self.context.extracted_fields.copy(),
                        "suggested_options": suggested_options
                    }
                    
                    return {
                        "type": "characteristics_confirmation",
                        "message": confirmation_message,
                        "extracted_fields": self.context.extracted_fields.copy(),
                        "suggested_options": suggested_options
                    }
                else:
                    return {
                        "type": "ready_for_search",
                        "extracted_fields": self.context.extracted_fields.copy()
                    }
        
        # Если пользователь отказался от уточнения или это новый запрос
        # A12: Не считаем короткие ответы (1-2 слова) отказом, если они могут быть характеристиками
        elif is_negative or (not is_clarification and not is_positive):
            # A12: Проверяем, не является ли ответ короткой характеристикой (например, "белые")
            word_count = len(original_query.split())
            is_short = word_count <= 2
            # Проверяем наличие маркеров характеристик в коротком ответе
            has_characteristic_markers = any(word in original_query.lower() for word in [
                'белый', 'белая', 'белое', 'красн', 'син', 'зелен', 'черн', 'желт',
                'больш', 'маленьк', 'средн', 'квадратн', 'кругл', 'прямоугольн'
            ])
            
            # A12: Если короткий ответ содержит маркеры характеристик - обрабатываем как уточнение
            if is_short and has_characteristic_markers and not is_negative:
                print(f"\n[Обработка ответа] 📝 Короткий ответ с характеристиками → обрабатываем как уточнение")
                self.context.pending_clarification = None
                # Обрабатываем как уточнение характеристики
                extracted = await self.extractor.extract(original_query, self.context)
                await self.context.update(extracted, extractor=self.extractor)
                
                # Продолжаем обработку
                return await self.process_message(original_query)
            
            print(f"\n[Обработка ответа] ❌ Пользователь отказался от уточнения / это новый запрос")
            # Очищаем pending_clarification
            self.context.pending_clarification = None
            
            # Если это новый запрос - очищаем контекст и обрабатываем как новый
            print(f"\n[Контекст] 🔄 Очистка контекста для нового запроса")
            self.context.clear()
            
            # Обрабатываем исходный запрос заново (без контекста)
            return await self.process_message(original_query)
        
        else:
            # Неясный ответ - интерпретируем как подтверждение уточнения
            print(f"\n[Обработка ответа] ⚠️  Неясный ответ, интерпретирую как уточнение")
            self.context.pending_clarification = None
            # Обрабатываем как уточнение
            intent = 'search_products'
            extracted = await self.extractor.extract(original_query, self.context)
            await self.context.update(extracted, extractor=self.extractor)
    
    async def _process_name_confirmation_response(self, user_response: str, pending: Dict[str, Any]) -> Dict[str, Any]:
        """Обработать ответ пользователя на подтверждение с перечнем полей (когда распознан name)"""
        extracted_fields = pending.get('extracted_fields', {})
        
        print(f"\n[ЗАПРОС КЛИЕНТА] Дословный текст: '{user_response}'")
        print(f"[Обработка подтверждения] 📋 Ответ пользователя: '{user_response}'")
        print(f"[Обработка подтверждения] 📋 Текущие поля: {json.dumps(extracted_fields, ensure_ascii=False, indent=2)}")
        
        response_lower = user_response.lower().strip()
        
        # C4: Проверка на информационные вопросы (text_only) - должны обрабатываться как новый запрос
        informational_question_markers = [
            'какие материалы используются', 'из какого материала', 'какой материал',
            'где производится', 'где изготавливается', 'кто производит', 'какой бренд',
            'что такое', 'расскажи про', 'информация о', 'производство',
            'какие размеры', 'какие цвета', 'какие варианты',
            'у тебя есть', 'есть ли у вас', 'у вас есть', 'продаете ли вы',
            'есть ли', 'имеются ли', 'представлены ли'
        ]
        is_informational_question = any(marker in response_lower for marker in informational_question_markers)
        
        if is_informational_question:
            # C4: Информационный вопрос - обрабатываем как новый запрос, не как ответ на подтверждение
            print(f"[Обработка подтверждения] ℹ️  Обнаружен информационный вопрос → обрабатываем как новый запрос (text_only)")
            # Очищаем pending и обрабатываем как новый запрос
            self.context.pending_clarification = None
            # Обрабатываем как новый запрос (будет классифицирован как text_only)
            return await self.process_message(user_response)
        
        # Определяем намерение пользователя
        # Подтверждение (не хочет ничего менять/добавлять)
        # Важно: используем точное совпадение или начало фразы, чтобы избежать ложных срабатываний
        positive_responses = ['да', 'да, все верно', 'все правильно', 'все верно', 'подтверждаю', 
                             'да, подтверждаю', 'да, правильно', 'все верно, ищи', 'да, ищи', 
                             'ищи', 'хорошо', 'ок', 'давай']
        
        # Хочет изменить/добавить
        change_responses = ['изменить', 'добавить', 'хочу изменить', 'хочу добавить', 'изменения', 
                           'добавления', 'нет', 'не', 'не то', 'неправильно', 'добавь', 'измени',
                           'добавить', 'изменить', 'хочу изменить', 'хочу добавить']
        
        # Проверяем положительные ответы более строго - только если это отдельное слово или начало фразы
        # Это предотвращает ложные срабатывания на ответы типа "с бокалами" (где "с" не является подтверждением)
        is_positive = False
        response_words = response_lower.split()
        for pos in positive_responses:
            pos_words = pos.split()
            # Проверяем точное совпадение или начало фразы
            if pos in response_lower:
                # Если это одно слово - проверяем точное совпадение
                if len(pos_words) == 1:
                    if pos in response_words:
                        is_positive = True
                        break
                # Если это фраза - проверяем начало ответа
                elif response_lower.startswith(pos) or f' {pos}' in response_lower:
                    is_positive = True
                    break
        
        is_change = any(change in response_lower for change in change_responses)
        
        # Проверяем, содержит ли ответ конкретные характеристики товара
        # Используем нечеткое сравнение с синонимами для лучшего распознавания
        product_keywords = [
            'цвет', 'материал', 'размер', 'стиль', 'назначение', 'белый', 'синий', 'красный',
            'хлопок', 'лен', 'фарфор', 'стекло', 'дерево', 'большой', 'маленький', 'средний',
            'классический', 'современный', 'мужская', 'женская', 'мужской', 'женский', 
            'детская', 'взрослая'
        ]
        
        # Нормализуем ответ для проверки
        normalized_response = normalize_text(user_response)
        has_product_details = check_keywords_fuzzy(normalized_response, product_keywords, threshold=0.85)
        
        # Проверяем наличие отрицаний (явных и неявных)
        has_negation = any(word in response_lower for word in [
            'не', 'нет', 'не хочу', 'не нужен', 'не нужна', 'не нужно',
            'вместо', 'а ', 'но не', 'кроме', 'исключая', 'только не'
        ])
        
        # Проверяем, короткий ли ответ (1-3 слова) - может быть характеристикой без ключевых слов (A9)
        word_count = len(response_lower.split())
        is_short_response = word_count <= 3
        
        # Проверяем, есть ли активный контекст поиска (для улучшенного fallback)
        has_active_context = bool(self.context.extracted_fields and len(self.context.extracted_fields) > 0)
        
        # C11: Проверка на "такой же [товар]" - это новый запрос с наследованием
        inheritance_markers = ['такой же', 'такая же', 'такое же', 'такие же']
        has_inheritance_marker = any(marker in response_lower for marker in inheritance_markers)
        if has_inheritance_marker:
            # Проверяем, извлечено ли новое название товара или изменены характеристики
            temp_extracted = await self.extractor.extract(user_response, None)
            new_name = temp_extracted.get('name', '').lower().strip()
            current_name = self.context.extracted_fields.get('name', '').lower().strip() if self.context.extracted_fields else ''
            
            # C5: Проверяем, есть ли изменения характеристик (room, color, style и т.д.)
            has_changes = False
            if temp_extracted:
                # Проверяем, извлечены ли какие-то характеристики (кроме name)
                for key in ['room', 'color', 'style', 'material', 'occasion', 'purpose']:
                    if temp_extracted.get(key) and temp_extracted[key].strip():
                        has_changes = True
                        break
                # Также проверяем exclude_* поля
                for key in temp_extracted.keys():
                    if key.startswith('exclude_') and temp_extracted.get(key) and temp_extracted[key].strip():
                        has_changes = True
                        break
            
            # C5: Если есть маркер "такая же" и (новое название ИЛИ изменения характеристик) - это новый запрос
            if new_name or has_changes:
                # C11/C5: "такая же [товар]" с новым названием или изменениями = новый запрос с наследованием
                reason = f"новое название товара '{new_name}'" if new_name else "изменения характеристик"
                print(f"\n[Обработка подтверждения] 🔄 Обнаружен маркер наследования 'такая же' + {reason} → новый запрос")
                self.context.pending_clarification = None
                # Обрабатываем как новый запрос (будет определено наследование в process_message)
                return await self.process_message(user_response)
        
        # A13: Проверка маркеров полной смены запроса (должна быть ПЕРЕД другими проверками)
        full_reset_markers = ['нет, забыл', 'нет забыл', 'ошибся', 'не то', 'не это', 'неправильно', 
                            'не то что нужно', 'не то, что нужно', 'забыл', 'не то имел в виду']
        has_full_reset = any(marker in response_lower for marker in full_reset_markers)
        
        if has_full_reset:
            # A13: Полная смена запроса - очищаем контекст
            print(f"\n[Обработка подтверждения] 🔄 Обнаружен маркер полной смены запроса → полная очистка контекста")
            self.context.clear()
            self.context.pending_clarification = None
            # Обрабатываем ответ как новый запрос
            return await self.process_message(user_response)
        
        # C11: Проверка на расплывчатые запросы ("что-то еще красивое") - всегда задаем вопрос
        ambiguous_phrases = ['что-то еще', 'что-то ещё', 'что-то красивое', 'что-то хорошее', 
                           'что-то интересное', 'что-то элегантное', 'что-то стильное']
        is_ambiguous_response = any(phrase in response_lower for phrase in ambiguous_phrases)
        # Дополнительная проверка: "что-то" + прилагательное
        if not is_ambiguous_response and 'что-то' in response_lower:
            import re
            if re.search(r'что-то\s+(еще|ещё)?\s*\w+(ое|ая|ое|ые|ий)', response_lower):
                is_ambiguous_response = True
        
        if is_ambiguous_response:
            print(f"\n[Обработка подтверждения] ⚠️  Обнаружен расплывчатый запрос → требуется уточнение")
            question = self.extractor.generate_characteristics_clarification_question(self.context.extracted_fields)
            if question:
                print(f"\n[Система] ❓ {question}")
                self.context.pending_clarification = {
                    "type": "characteristics_clarification",
                    "original_query": user_response,
                    "question_type": "field_clarification"
                }
                return {
                    "type": "needs_characteristics_clarification",
                    "question": question,
                    "question_type": "field_clarification",
                    "extracted_fields": self.context.extracted_fields.copy(),
                    "message": "Требуется уточнение характеристики"
                }
        
        # A9: Если ответ очень короткий (1-2 слова) и не является явным подтверждением - 
        # сначала попробуем извлечь характеристику, и только если ничего не извлечено - задаем вопрос
        if is_short_response and word_count <= 2 and not is_positive and not is_change:
            print(f"\n[Обработка подтверждения] ⚠️  Очень короткий ответ на подтверждение → пытаемся извлечь характеристику")
            
            # C1: Попытка извлечь характеристику из короткого ответа
            temp_extracted = await self.extractor.extract(user_response, self.context)
            has_extracted_fields = any(v and v.strip() for v in temp_extracted.values() if v and isinstance(v, str))
            
            if has_extracted_fields:
                # Если что-то извлечено - обновляем контекст и показываем обновленное подтверждение
                print(f"\n[Обработка подтверждения] ✅ Извлечены характеристики из короткого ответа: {self._format_extracted_fields(temp_extracted)}")
                await self.context.update(temp_extracted, extractor=self.extractor)
                
                # Показываем обновленное подтверждение
                confirmation_message = self.extractor.generate_name_confirmation_message(self.context.extracted_fields)
                print(f"\n[Система] 💬 {confirmation_message}")
                
                self.context.pending_clarification = {
                    "type": "name_confirmation",
                    "extracted_fields": self.context.extracted_fields.copy()
                }
                
                return {
                    "type": "name_confirmation",
                    "message": confirmation_message,
                    "extracted_fields": self.context.extracted_fields.copy()
                }
            else:
                # Если ничего не извлечено - задаем уточняющий вопрос
                print(f"\n[Обработка подтверждения] ⚠️  Не удалось извлечь характеристики → задаем уточняющий вопрос")
                question = self.extractor.generate_characteristics_clarification_question(self.context.extracted_fields)
                if question:
                    print(f"\n[Система] ❓ {question}")
                    self.context.pending_clarification = {
                        "type": "characteristics_clarification",
                        "original_query": user_response,
                        "question_type": "field_clarification"
                    }
                    return {
                        "type": "needs_characteristics_clarification",
                        "question": question,
                        "question_type": "field_clarification",
                        "extracted_fields": self.context.extracted_fields.copy(),
                        "message": "Требуется уточнение характеристики"
                    }
        
        # УЛУЧШЕНИЕ: Проверяем, содержит ли ответ конкретные характеристики или названия товаров
        # Если после "да" есть конкретные слова - это уточнение, а не подтверждение
        # Сначала пытаемся извлечь характеристики из ответа
        temp_extracted = await self.extractor.extract(user_response, self.context)
        has_extracted_info = any(
            v and v.strip() and k != 'exclude_color' and not k.startswith('exclude_')
            for k, v in temp_extracted.items()
        )
        
        # Проверяем, есть ли в ответе названия товаров или характеристики
        # Ключевые слова, которые указывают на уточнение (даже если есть "да")
        # ВАЖНО: Если в ответе есть "или" - это обычно уточнение вариантов
        has_or_keyword = ' или ' in response_lower or response_lower.startswith('или ') or response_lower.endswith(' или')
        
        clarification_keywords = [
            'кулон', 'цепочка', 'серьги', 'кольцо', 'браслет', 'подвеска',
            'кружка', 'тарелка', 'блюдо', 'ваза', 'поднос', 'салатник',
            'пижама', 'халат', 'постельное', 'белье', 'полотенце',
            'белый', 'красный', 'синий', 'черный', 'зеленый', 'желтый',
            'серебро', 'золото', 'фарфор', 'стекло', 'хлопок', 'лен',
            'большой', 'маленький', 'средний', 'квадратный', 'круглый',
            'украшение', 'украшения'  # Добавлено для контекста "украшение" → "кулон или цепочка"
        ]
        has_clarification_keywords = any(keyword in response_lower for keyword in clarification_keywords) or has_or_keyword
        
        # ОПТИМИЗАЦИЯ: Если ответ содержит характеристики товара - это не подтверждение, а уточнение
        # Даже если есть положительные слова, но есть характеристики - обрабатываем как уточнение
        if is_positive and not has_product_details and not has_negation and not is_short_response and not (has_extracted_info or has_clarification_keywords):
            # Пользователь подтвердил и не хочет ничего менять → готовы к поиску
            # Но НЕ запускаем поиск автоматически - только по Tab или команде 'search'
            print(f"\n[Обработка подтверждения] ✅ Пользователь подтвердил характеристики")
            self.context.pending_clarification = None
            
            # Не запускаем поиск автоматически - только по Tab или команде 'search'
            print(f"\n[Система] ✅ Готово к поиску!")
            print(f"[Система] 💡 Нажмите Tab или введите 'search' для запуска поиска")
            
            return {
                "type": "ready_for_search",
                "extracted_fields": extracted_fields.copy(),
                "confirmed": True
                # Убрано сообщение "Готово к поиску" - пользователь сам решает, когда начать поиск
            }
        elif is_positive and is_short_response and has_product_details:
            # Короткий ответ с характеристиками - это уточнение, а не подтверждение
            print(f"\n[Обработка подтверждения] 📝 Короткий ответ с характеристиками → обрабатываем как уточнение")
            # Продолжаем обработку как уточнение (попадет в следующую ветку)
        elif is_change or has_product_details or has_negation or (is_short_response and not is_positive and has_active_context):
            # Пользователь хочет изменить или добавить что-то, или есть отрицание, 
            # или короткий ответ без подтверждения с активным контекстом (fallback на LLM)
            print(f"\n[Обработка подтверждения] ✏️  Пользователь хочет изменить/добавить характеристики или есть отрицание")
            if is_short_response and not has_product_details and not has_negation:
                print(f"[Обработка подтверждения] 💡 Короткий ответ без ключевых слов → используем LLM для извлечения")
            print(f"[Обработка подтверждения] 💬 Ответ пользователя: '{user_response}'")
            
            # Нормализуем ответ перед извлечением
            normalized_response = normalize_text(user_response)
            
            # Извлекаем изменения из ответа пользователя
            print(f"\n[Извлечение] ⏳ Извлекаю изменения из ответа...")
            extracted_changes = await self.extractor.extract(user_response, self.context)
            
            # Обновляем контекст с изменениями
            # Если есть отрицание или пустые поля - удаляем их из контекста
            # exclude_* поля обрабатываются автоматически в update() - они сохраняются отдельно
            should_remove_empty = has_negation or any(
                key in extracted_changes and not (extracted_changes[key] and extracted_changes[key].strip())
                for key in ['color', 'material', 'size', 'style', 'room', 'purpose', 'collection', 'occasion']
            )
            
            # C2: Логика накопления exclude_* полей при изменении характеристик
            for field_name in ['color', 'material', 'size', 'style', 'room', 'purpose']:
                exclude_field = f'exclude_{field_name}'
                current_value = self.context.extracted_fields.get(field_name, '')
                new_value = extracted_changes.get(field_name, '')
                
                # Если значение изменилось (не пустое и не совпадает)
                if current_value and current_value.strip():
                    if new_value and new_value.strip() and current_value.strip() != new_value.strip():
                        # Значение изменилось - добавляем предыдущее в exclude_*
                        current_exclude = self.context.extracted_fields.get(exclude_field, '')
                        if current_exclude and current_exclude.strip():
                            # Проверяем, не дублируется ли значение
                            exclude_list = [x.strip() for x in current_exclude.split(',')]
                            if current_value.strip() not in exclude_list:
                                exclude_list.append(current_value.strip())
                                extracted_changes[exclude_field] = ', '.join(exclude_list)
                                print(f"[C2] Накопление exclude_{field_name} при подтверждении: добавлен '{current_value.strip()}' → '{exclude_list}'")
                        else:
                            # Первое исключение
                            extracted_changes[exclude_field] = current_value.strip()
                            print(f"[C2] Первое исключение exclude_{field_name} при подтверждении: '{current_value.strip()}'")
            
            # Обновляем контекст (exclude_* поля обрабатываются автоматически в update())
            await self.context.update(extracted_changes, remove_empty=should_remove_empty, extractor=self.extractor)
            
            print(f"\n[Извлечение] Извлеченные изменения:")
            print(self._format_extracted_fields(extracted_changes))
            print(f"\n[Контекст] 📋 Обновленные поля:")
            print(self._format_extracted_fields(self.context.extracted_fields))
            
            # Возвращаемся с тем же вопросом подтверждения с учетом изменений
            confirmation_message = self.extractor.generate_name_confirmation_message(self.context.extracted_fields)
            print(f"\n[Система] 💬 {confirmation_message}")
            
            self.context.pending_clarification = {
                "type": "name_confirmation",
                "extracted_fields": self.context.extracted_fields.copy(),
                "question_type": "name_confirmation"
            }
            
            return {
                "type": "name_confirmation",
                "message": confirmation_message,
                "extracted_fields": self.context.extracted_fields.copy(),
                "suggested_options": ["Да, все верно", "Хочу изменить", "Хочу добавить"]
            }
        else:
            # Неясная ситуация → уточняем запрос
            print(f"\n[Обработка подтверждения] ⚠️  Неясная ситуация → уточняем запрос")
            
            question = "Уточните, пожалуйста: желаете что-то изменить или добавить в описании товара, или все верно и можно искать?"
            print(f"\n[Система] ❓ {question}")
            
            self.context.pending_clarification = {
                "type": "name_confirmation",
                "extracted_fields": self.context.extracted_fields.copy(),
                "question_type": "name_confirmation"
            }
            
            return {
                "type": "needs_clarification",
                "extracted_fields": self.context.extracted_fields.copy(),
                "question": question,
                "message": "Требуется уточнение намерения пользователя"
            }
    
    async def _process_confirmation_response(self, user_response: str, pending: Dict[str, Any]) -> Dict[str, Any]:
        """Обработать ответ пользователя на подтверждение характеристик"""
        extracted_fields = pending.get('extracted_fields', {})
        suggested_options = pending.get('suggested_options', [])
        
        print(f"\n[ЗАПРОС КЛИЕНТА] Дословный текст: '{user_response}'")
        print(f"[Обработка подтверждения] 📋 Ответ пользователя: '{user_response}'")
        print(f"[Обработка подтверждения] 📋 Текущие характеристики: {json.dumps(extracted_fields, ensure_ascii=False, indent=2)}")
        
        response_lower = user_response.lower().strip()
        
        # C4: Проверка на информационные вопросы (text_only) - должны обрабатываться как новый запрос
        informational_question_markers = [
            'какие материалы используются', 'из какого материала', 'какой материал',
            'где производится', 'где изготавливается', 'кто производит', 'какой бренд',
            'что такое', 'расскажи про', 'информация о', 'производство',
            'какие размеры', 'какие цвета', 'какие варианты',
            'у тебя есть', 'есть ли у вас', 'у вас есть', 'продаете ли вы',
            'есть ли', 'имеются ли', 'представлены ли'
        ]
        is_informational_question = any(marker in response_lower for marker in informational_question_markers)
        
        if is_informational_question:
            # C4: Информационный вопрос - обрабатываем как новый запрос, не как ответ на подтверждение
            print(f"[Обработка подтверждения] ℹ️  Обнаружен информационный вопрос → обрабатываем как новый запрос (text_only)")
            # Очищаем pending и обрабатываем как новый запрос
            self.context.pending_clarification = None
            # Обрабатываем как новый запрос (будет классифицирован как text_only)
            return await self.process_message(user_response)
        
        # Определяем тип ответа
        positive_responses = ['да', 'да, все верно', 'все правильно', 'все верно', 'подтверждаю', 'да, подтверждаю', 'да, правильно']
        negative_responses = ['нет', 'не', 'не то', 'неправильно', 'нет, это не то', 'изменить', 'изменения']
        change_responses = ['изменить', 'добавить', 'изменить', 'хочу изменить', 'хочу добавить', 'изменения', 'добавления']
        
        # УЛУЧШЕНИЕ: Проверяем, содержит ли ответ конкретные характеристики или названия товаров
        # Если после "да" есть конкретные слова - это уточнение, а не подтверждение
        # Сначала пытаемся извлечь характеристики из ответа
        temp_extracted = await self.extractor.extract(user_response, self.context)
        has_extracted_info = any(
            v and v.strip() and k != 'exclude_color' and not k.startswith('exclude_')
            for k, v in temp_extracted.items()
        )
        
        # Проверяем, есть ли в ответе названия товаров или характеристики
        # Ключевые слова, которые указывают на уточнение (даже если есть "да")
        # ВАЖНО: Если в ответе есть "или" - это обычно уточнение вариантов
        has_or_keyword = ' или ' in response_lower or response_lower.startswith('или ') or response_lower.endswith(' или')
        
        clarification_keywords = [
            'кулон', 'цепочка', 'серьги', 'кольцо', 'браслет', 'подвеска',
            'кружка', 'тарелка', 'блюдо', 'ваза', 'поднос', 'салатник',
            'пижама', 'халат', 'постельное', 'белье', 'полотенце',
            'белый', 'красный', 'синий', 'черный', 'зеленый', 'желтый',
            'серебро', 'золото', 'фарфор', 'стекло', 'хлопок', 'лен',
            'большой', 'маленький', 'средний', 'квадратный', 'круглый',
            'украшение', 'украшения'  # Добавлено для контекста "украшение" → "кулон или цепочка"
        ]
        has_clarification_keywords = any(keyword in response_lower for keyword in clarification_keywords) or has_or_keyword
        
        # Если есть "да" но также есть конкретные характеристики или названия - это уточнение
        is_positive = any(pos in response_lower for pos in positive_responses) and not (has_extracted_info or has_clarification_keywords)
        is_negative = any(neg in response_lower for neg in negative_responses)
        is_change = any(change in response_lower for change in change_responses) or (has_extracted_info or has_clarification_keywords) or not (is_positive or is_negative)
        
        if is_positive:
            # Пользователь подтвердил характеристики (без уточнений)
            print(f"\n[Обработка подтверждения] ✅ Пользователь подтвердил характеристики")
            self.context.pending_clarification = None
            return {
                "type": "ready_for_search",
                "extracted_fields": extracted_fields.copy(),
                "confirmed": True
            }
        elif is_change or (is_negative and not is_positive):
            # Пользователь хочет изменить или добавить характеристики
            print(f"\n[Обработка подтверждения] ✏️  Пользователь хочет изменить/добавить характеристики")
            print(f"[Обработка подтверждения] 💬 Ответ пользователя: '{user_response}'")
            
            # Очищаем pending и обрабатываем ответ как новый запрос с уточнениями
            self.context.pending_clarification = None
            
            # Извлекаем изменения из ответа пользователя
            print(f"\n[Извлечение] ⏳ Извлекаю изменения из ответа...")
            extracted_changes = await self.extractor.extract(user_response, self.context)
            
            # УЛУЧШЕНИЕ: Если изменился name, но новый name семантически связан с текущим - это уточнение
            # Например: "украшение" → "кулон или цепочка" - это уточнение, а не новый товар
            current_name = self.context.extracted_fields.get('name', '').lower().strip()
            new_name = extracted_changes.get('name', '').lower().strip()
            
            # Проверяем семантическую связь между текущим и новым name
            # Если текущий name - общее понятие, а новый - конкретное, это уточнение
            general_to_specific = {
                'украшение': ['кулон', 'цепочка', 'серьги', 'кольцо', 'браслет', 'подвеска'],
                'посуда': ['кружка', 'тарелка', 'блюдо', 'ваза', 'поднос', 'салатник', 'бокал', 'чашка'],
                'текстиль': ['пижама', 'халат', 'постельное', 'белье', 'полотенце', 'носки'],
                'декор': ['ваза', 'подсвечник', 'панно', 'картина']
            }
            
            is_name_clarification = False
            if current_name and new_name:
                for general, specifics in general_to_specific.items():
                    if general in current_name:
                        # Проверяем, содержит ли новый name одно из конкретных значений
                        # Также обрабатываем "или" - разбиваем на части
                        new_name_parts = []
                        if ' или ' in new_name:
                            new_name_parts = [p.strip() for p in new_name.split(' или ')]
                        elif 'или ' in new_name:
                            new_name_parts = [p.strip() for p in new_name.split('или ')]
                        elif ' или' in new_name:
                            new_name_parts = [p.strip() for p in new_name.split(' или')]
                        else:
                            new_name_parts = [new_name]
                        
                        # Проверяем, есть ли хотя бы одно конкретное значение
                        if any(part in specifics for part in new_name_parts):
                            is_name_clarification = True
                            print(f"[Обработка подтверждения] 🔄 Обнаружено уточнение name: '{current_name}' → '{new_name}' (общее → конкретное)")
                            # Если есть "или", сохраняем оба варианта через запятую или выбираем первый
                            if len(new_name_parts) > 1:
                                # Сохраняем первый вариант как основной, остальные можно добавить в features или quantity
                                extracted_changes['name'] = new_name_parts[0]
                                if len(new_name_parts) > 1:
                                    # Добавляем альтернативные варианты в features
                                    alternatives = ', '.join(new_name_parts[1:])
                                    current_features = self.context.extracted_fields.get('features', '')
                                    if current_features:
                                        extracted_changes['features'] = f"{current_features}, альтернатива: {alternatives}"
                                    else:
                                        extracted_changes['features'] = f"альтернатива: {alternatives}"
                            break
            
            # C2: Логика накопления exclude_* полей при изменении характеристик (для ответов на подтверждение характеристик)
            # ВАЖНО: Если name изменился, но это уточнение (общее → конкретное), НЕ добавляем в exclude_name
            for field_name in ['color', 'material', 'size', 'style', 'room', 'purpose']:
                exclude_field = f'exclude_{field_name}'
                current_value = self.context.extracted_fields.get(field_name, '')
                new_value = extracted_changes.get(field_name, '')
                
                # Если значение изменилось (не пустое и не совпадает)
                if current_value and current_value.strip():
                    if new_value and new_value.strip() and current_value.strip() != new_value.strip():
                        # Значение изменилось - добавляем предыдущее в exclude_*
                        current_exclude = self.context.extracted_fields.get(exclude_field, '')
                        if current_exclude and current_exclude.strip():
                            # Проверяем, не дублируется ли значение
                            exclude_list = [x.strip() for x in current_exclude.split(',')]
                            if current_value.strip() not in exclude_list:
                                exclude_list.append(current_value.strip())
                                extracted_changes[exclude_field] = ', '.join(exclude_list)
                                print(f"[C2] Накопление exclude_{field_name} при подтверждении характеристик: добавлен '{current_value.strip()}' → '{exclude_list}'")
                        else:
                            # Первое исключение
                            extracted_changes[exclude_field] = current_value.strip()
                            print(f"[C2] Первое исключение exclude_{field_name} при подтверждении характеристик: '{current_value.strip()}'")
            
            # Обновляем контекст с изменениями
            await self.context.update(extracted_changes, extractor=self.extractor)
            
            print(f"\n[Извлечение] Извлеченные изменения:")
            print(self._format_extracted_fields(extracted_changes))
            print(f"\n[Контекст] 📋 Обновленные характеристики:")
            print(self._format_extracted_fields(self.context.extracted_fields))
            
            # Снова предлагаем подтверждение (или если достаточно данных - готов к поиску)
            needs_clarification = self.extractor.needs_clarification(self.context.extracted_fields)
            
            if needs_clarification:
                question = self.extractor.generate_clarification_question(self.context.extracted_fields)
                if question:
                    print(f"\n[Система] ⚠️  Нужны уточнения")
                    print(f"[Система] ❓ {question}")
                    self.context.questions_asked.append(question)
                    return {
                        "type": "needs_clarification",
                        "extracted_fields": self.context.extracted_fields.copy(),
                        "question": question
                    }
            else:
                # Предлагаем подтверждение снова
                confirmation_data = await self.confirmation_generator.generate_confirmation(self.context.extracted_fields)
                if confirmation_data:
                    confirmation_message = confirmation_data.get('message', '')
                    suggested_options = confirmation_data.get('suggested_options', [])
                else:
                    # Если generate_confirmation вернул None, используем базовое форматирование
                    confirmation_message = self._format_confirmation_message(self.context.extracted_fields)
                    suggested_options = []
                    print(f"\n[Система] ⚠️  generate_confirmation вернул None, используем базовое форматирование")
                
                print(f"\n[Система] ✅ Предложение подтверждения обновленных характеристик:")
                print(f"[Система] 💬 {confirmation_message}")
                if suggested_options:
                    print(f"[Система] 💡 Варианты ответа: {', '.join(suggested_options)}")
                
                self.context.pending_clarification = {
                    "type": "characteristics_confirmation",
                    "extracted_fields": self.context.extracted_fields.copy(),
                    "suggested_options": suggested_options
                }
                
                return {
                    "type": "characteristics_confirmation",
                    "message": confirmation_message,
                    "extracted_fields": self.context.extracted_fields.copy(),
                    "suggested_options": suggested_options
                }
        else:
            # Неясный ответ - пытаемся извлечь информацию и интерпретируем как изменение
            print(f"\n[Обработка подтверждения] ⚠️  Неясный ответ, пытаюсь извлечь информацию и интерпретирую как изменение")
            # Очищаем pending и обрабатываем ответ как изменение
            self.context.pending_clarification = None
            
            # Пытаемся извлечь информацию из ответа
            extracted_changes = await self.extractor.extract(user_response, self.context)
            has_extracted_changes = any(
                v and v.strip() and k != 'exclude_color' and not k.startswith('exclude_')
                for k, v in extracted_changes.items()
            )
            
            if has_extracted_changes:
                # Если что-то извлечено - обновляем контекст
                await self.context.update(extracted_changes, extractor=self.extractor)
                print(f"\n[Извлечение] Извлеченные изменения из неясного ответа:")
                print(self._format_extracted_fields(extracted_changes))
                print(f"\n[Контекст] 📋 Обновленные характеристики:")
                print(self._format_extracted_fields(self.context.extracted_fields))
                
                # Предлагаем подтверждение снова
                confirmation_data = await self.confirmation_generator.generate_confirmation(self.context.extracted_fields)
                if confirmation_data:
                    confirmation_message = confirmation_data.get('message', '')
                    suggested_options = confirmation_data.get('suggested_options', [])
                else:
                    # Если generate_confirmation вернул None, используем базовое форматирование
                    confirmation_message = self._format_confirmation_message(self.context.extracted_fields)
                    suggested_options = []
                    print(f"\n[Система] ⚠️  generate_confirmation вернул None, используем базовое форматирование")
                
                print(f"\n[Система] ✅ Предложение подтверждения обновленных характеристик:")
                print(f"[Система] 💬 {confirmation_message}")
                if suggested_options:
                    print(f"[Система] 💡 Варианты ответа: {', '.join(suggested_options)}")
                
                self.context.pending_clarification = {
                    "type": "characteristics_confirmation",
                    "extracted_fields": self.context.extracted_fields.copy(),
                    "suggested_options": suggested_options
                }
                
                return {
                    "type": "characteristics_confirmation",
                    "message": confirmation_message,
                    "extracted_fields": self.context.extracted_fields.copy(),
                    "suggested_options": suggested_options
                }
            else:
                # Если ничего не извлечено - задаем уточняющий вопрос
                print(f"\n[Обработка подтверждения] ❓ Не удалось извлечь информацию из ответа → задаем уточняющий вопрос")
                question = self.extractor.generate_characteristics_clarification_question(self.context.extracted_fields)
                if question:
                    print(f"\n[Система] ❓ {question}")
                    self.context.pending_clarification = {
                        "type": "characteristics_clarification",
                        "original_query": user_response,
                        "question_type": "field_clarification"
                    }
                    return {
                        "type": "needs_characteristics_clarification",
                        "question": question,
                        "question_type": "field_clarification",
                        "extracted_fields": self.context.extracted_fields.copy(),
                        "message": question
                    }
                else:
                    # Если не удалось сгенерировать вопрос - возвращаем готовность к поиску
                    return {
                        "type": "ready_for_search",
                        "extracted_fields": self.context.extracted_fields.copy()
                    }
    
    def _has_fallback_clarification_markers(self, query: str) -> bool:
        """Проверка маркеров уточнений как fallback (когда LLM не уверена)"""
        query_lower = query.lower().strip()
        word_count = len(query_lower.split())
        
        # Только базовые маркеры как fallback (примеры, не полный список)
        fallback_markers = [
            "породы", "порода", "материал", "цвет", "размер",
            "для", "под", "на", "в", "стиль", "дизайн"
        ]
        
        has_marker = any(marker in query_lower for marker in fallback_markers)
        is_short = word_count <= 4
        
        return has_marker and is_short
    
    def _is_likely_product_clarification(self, query: str, current_intent: str) -> bool:
        """Проверить, является ли запрос уточнением к поиску товаров"""
        if not self.context.extracted_fields:
            return False
        
        query_lower = query.lower().strip()
        word_count = len(query_lower.split())
        
        # Маркеры характеристик товара (которые могут быть уточнениями)
        product_clarification_markers = [
            "производство", "где производится", "место производства",
            "бренд", "марка", "производитель",
            "материал", "из чего",
            "цвет", "размер",
            "коллекция", "серия",
            "стиль", "дизайн",
            "для чего", "назначение",
            "помещение", "комната",
            "повод", "событие",
            "цена", "стоимость",
            "породы", "порода",  # для дерева
            "разновидность", "тип", "вид"
        ]
        
        # Проверяем, содержит ли запрос маркеры характеристик товара
        has_clarification_marker = any(marker in query_lower for marker in product_clarification_markers)
        
        # Проверка 1: Если запрос очень короткий (1-3 слова) И есть активный контекст поиска
        # И классификатор неуверен (низкий confidence) - скорее всего уточнение
        is_very_short = word_count <= 3
        is_unclear_intent = current_intent in ['text_only', 'navigate']
        
        # Проверка 2: Семантическая связность с контекстом
        # Если запрос является продолжением характеристик из контекста
        context_has_material = 'material' in self.context.extracted_fields
        context_has_color = 'color' in self.context.extracted_fields
        context_has_category = 'category' in self.context.extracted_fields
        
        # Маркеры продолжения уточнений
        continuation_markers = [
            "редкой", "редкий", "особой", "особый",
            "дорогой", "дешевый", "красивый", "красивая",
            "большой", "маленький", "средний",
            "для", "под", "на", "в"
        ]
        has_continuation_marker = any(marker in query_lower for marker in continuation_markers)
        
        # Если запрос содержит слова, которые могут уточнять материал/цвет/категорию
        # И есть соответствующий контекст - это уточнение
        if (context_has_material or context_has_color or context_has_category) and is_very_short:
            # Если запрос короткий и содержит маркеры продолжения или характеристик
            if has_continuation_marker or has_clarification_marker:
                return True
            
            # Если это просто прилагательное или описание - тоже может быть уточнением
            # (например, "редкой породы" уточняет материал "дерево")
            if is_very_short and word_count >= 2:
                # Проверяем, может ли это быть уточнением материала/цвета/стиля
                material_related_words = ["породы", "порода", "вида", "типа", "сорта", "сорт"]
                if any(word in query_lower for word in material_related_words):
                    return True
        
        # Проверка 3: Если запрос короткий и содержит маркер характеристики
        if is_unclear_intent and has_clarification_marker and is_very_short:
            return True
        
        # Проверка 4: Если это короткий запрос после недавнего поиска товаров
        # и классификатор неуверен - скорее всего уточнение
        if is_unclear_intent and is_very_short and len(self.context.extracted_fields) >= 2:
            # Если в контексте есть несколько полей и запрос короткий - вероятно уточнение
            return True
        
        return False
    
    async def process_message(self, user_message: str) -> Dict[str, Any]:
        """Обработать сообщение пользователя"""
        print(f"\n{'='*80}")
        print(f"[ЗАПРОС КЛИЕНТА] Дословный текст: '{user_message}'")
        print(f"{'='*80}")
        
        # ОПТИМИЗАЦИЯ: Если поиск был завершен и пришел запрос с маркерами нового запроса - очищаем контекст
        if self.context.search_completed:
            user_lower = user_message.lower().strip()
            # Маркеры нового запроса
            new_query_markers = [
                "ищу", "хочу", "найди", "найти", "покажи", "покажите",
                "нужен", "нужна", "нужно", "нужны",
                "ищем", "ищут", "искать", "искал", "искала",
                "хочу купить", "хочу приобрести", "нужно купить",
                "еще ", "еще хочу", "еще нужен", "также ", "а также", "плюс ", "и еще ",
                "другой товар", "что-то другое", "не это", "не то"
            ]
            # Проверяем первые слова запроса (до 3 слов для фраз типа "хочу купить")
            first_words = " ".join(user_lower.split()[:3])
            has_new_query_marker = any(marker in first_words or marker in user_lower for marker in new_query_markers)
            
            # Быстрое извлечение для проверки нового названия товара
            if has_new_query_marker:
                # Пробуем быстро определить, есть ли новое название товара
                # Если есть маркеры нового запроса, вероятно это новый запрос
                print(f"\n[Контекст] 🔄 Обнаружен новый запрос после поиска → очистка контекста")
                self.context.clear()
                self.context.search_completed = False
                self.context.pending_clarification = None
            else:
                # Если нет явных маркеров, но есть pending_clarification - проверяем дальше
                # Если нет pending_clarification, но search_completed - это может быть уточнение
                pass
        
        # ПРОВЕРКА: Если есть ожидаемый ответ на уточняющий вопрос - обрабатываем его
        if self.context.pending_clarification:
            print(f"\n[Обработка ответа] 📝 Получен ответ на уточняющий вопрос")
            return await self._process_clarification_response(user_message)
        
        # Инициализация переменных контекстного анализа (на случай, если они используются до анализа)
        contextual_intent = None
        contextual_is_new = False
        contextual_is_clarification = False
        contextual_is_ambiguous = False
        contextual_has_inheritance = False
        contextual_inherited_fields = []
        contextual_exclude_fields = []
        contextual_should_accumulate_exclude = False
        contextual_is_full_reset = False
        contextual_is_product_question = False
        contextual_confidence = 0.0
        contextual_reason = ""
        
        # ОПТИМИЗАЦИЯ: Параллельное выполнение независимых анализов
        # Классификация и контекстный анализ могут выполняться параллельно, если есть контекст
        user_lower_check = user_message.lower().strip()
        
        # C4: Проверка на информационные вопросы ДО контекстного анализа
        informational_question_markers = [
            'какие материалы используются', 'из какого материала', 'какой материал',
            'где производится', 'где изготавливается', 'кто производит', 'какой бренд',
            'что такое', 'расскажи про', 'информация о', 'производство',
            'какие размеры', 'какие цвета', 'какие варианты',
            'у тебя есть', 'есть ли у вас', 'у вас есть', 'продаете ли вы',
            'есть ли', 'имеются ли', 'представлены ли'
        ]
        is_informational_question = any(marker in user_lower_check for marker in informational_question_markers)
        
        # Определяем, нужно ли выполнять контекстный анализ параллельно
        should_do_contextual = (self.context.extracted_fields and 
                               not (is_informational_question))
        
        # Параллельно выполняем классификацию и контекстный анализ (если нужно)
        print("\n[Анализ] ⏳ Параллельный анализ запроса...")
        tasks = [self.classifier.classify(user_message)]
        if should_do_contextual:
            tasks.append(self.contextual_analyzer.analyze(
                current_query=user_message,
                context=self.context,
                conversation_history=self.context.get_recent_history(3)
            ))
        else:
            tasks.append(None)  # Заглушка для сохранения индексов
        
        # Выполняем анализы параллельно
        results = await asyncio.gather(*[t for t in tasks if t is not None], return_exceptions=True)
        
        # Обрабатываем результаты классификации
        classification = results[0] if not isinstance(results[0], Exception) else {"intent": "text_only", "slots": {}, "confidence": 0.0, "error": str(results[0])}
        if isinstance(results[0], Exception):
            logger.error(f"Ошибка классификации: {results[0]}")
        
        intent = classification.get('intent', 'text_only')
        confidence = classification.get('confidence', 0.0)
        slots = classification.get('slots', {})
        
        print(f"[Классификация] ─────────────────────────────")
        print(f"  Intent: {intent}")
        print(f"  Confidence: {confidence:.2f}")
        if slots:
            print(f"  Slots: {json.dumps(slots, ensure_ascii=False)}")
        
        # Обрабатываем результаты контекстного анализа (если выполнялся)
        if should_do_contextual and len(results) > 1:
            contextual_analysis = results[1] if not isinstance(results[1], Exception) else None
            if isinstance(results[1], Exception):
                logger.error(f"Ошибка контекстного анализа: {results[1]}")
                contextual_analysis = None
        else:
            contextual_analysis = None
        
        # A12: Проверка на продолжение поиска после вопроса (маркеры "такой же", новый товар)
        # Должна быть ДО проверки text_only/navigate, чтобы не потерять контекст
        if intent in ['text_only', 'navigate'] and self.context.extracted_fields:
            user_lower = user_message.lower()
            # Маркеры наследования и продолжения поиска
            inheritance_markers = ['такой же', 'такая же', 'такое же', 'такие же', 
                                  'в том же', 'в той же', 'в том же стиле', 'в том же цвете']
            has_inheritance_marker = any(marker in user_lower for marker in inheritance_markers)
            # Проверяем, есть ли в запросе название товара (может быть продолжением поиска)
            product_markers = ['поднос', 'подносы', 'тарелка', 'тарелки', 'кружка', 'кружки', 
                              'ваза', 'вазы', 'посуда', 'текстиль', 'декор', 'сережки', 'серёжки']
            has_product_marker = any(marker in user_lower for marker in product_markers)
            
            # A12: Если есть маркер наследования или название товара - это продолжение поиска
            if has_inheritance_marker or has_product_marker:
                intent = 'search_products'
                print(f"[Контекст] 🔍 Обнаружен маркер продолжения поиска → переопределение intent на search_products")
        
        # Проверка: если есть активный контекст поиска товаров, используем контекстный анализ
        # C9: Если это вопрос о товаре после подтверждения - это уточнение, не text_only
        # C4: НО если это явный информационный вопрос - НЕ переопределяем контекстом
        if contextual_analysis and intent != 'search_products' and not (is_informational_question and intent == 'text_only'):
            # Используем результаты контекстного анализа
            print(f"\n[Контекстный анализ] ✅ Результаты контекстного анализа получены")
            # Сохраняем для тестов
            self.last_contextual_analysis = contextual_analysis
            
            # Извлекаем результаты контекстного анализа
            contextual_intent = contextual_analysis.get('intent', 'search_products')
            contextual_is_new = contextual_analysis.get('is_new_query', False)
            contextual_is_clarification = contextual_analysis.get('is_clarification', False)
            contextual_is_ambiguous = contextual_analysis.get('is_ambiguous', False)
            contextual_has_inheritance = contextual_analysis.get('has_inheritance', False)
            contextual_inherited_fields = contextual_analysis.get('inherited_fields') or []
            contextual_exclude_fields = contextual_analysis.get('exclude_fields') or []
            contextual_should_accumulate_exclude = contextual_analysis.get('should_accumulate_exclude', False)
            contextual_is_full_reset = contextual_analysis.get('is_full_reset', False)
            contextual_is_product_question = contextual_analysis.get('is_product_question', False)
            contextual_confidence = contextual_analysis.get('confidence', 0.5)
            contextual_reason = contextual_analysis.get('reason', 'Не указано')
            
            # C4: Если классификатор определил text_only или list_sections с высокой уверенностью - НЕ переопределяем контекстом
            # C7: НО если это расплывчатый запрос в контексте поиска ("что-нибудь", "что-то") - переопределяем
            vague_query_markers = ['что-нибудь', 'что-то', 'что-то такое', 'что-нибудь такое', 
                                   'что-то интересное', 'что-нибудь интересное', 'что-то красивое', 
                                   'что-нибудь красивое', 'что-то стильное', 'что-нибудь стильное']
            is_vague_query = any(marker in user_lower_check for marker in vague_query_markers)
            
            if intent in ['text_only', 'list_sections'] and confidence >= 0.8 and not is_vague_query:
                print(f"[Контекстный анализ] ⚠️  Явный запрос {intent} с высокой уверенностью ({confidence:.2f}) → НЕ переопределяем контекстом")
                # Не используем контекстный анализ для переопределения
                is_clarification = False
                clarification_confidence = 0.0
                clarification_reason = f"Явный запрос {intent} не требует переопределения"
                clarifies_field = None
            elif is_vague_query and intent == 'text_only' and self.context.extracted_fields:
                # C7: Расплывчатый запрос в контексте поиска - переопределяем на search_products
                print(f"[Контекстный анализ] 🔄 Расплывчатый запрос в контексте поиска → переопределение intent: {intent} → search_products")
                intent = 'search_products'
                is_clarification = True
                clarification_confidence = 0.8
                clarification_reason = "Расплывчатый запрос в контексте активного поиска товаров"
                clarifies_field = None
            # Используем контекстный анализ для определения, является ли это вопросом о товаре
            elif contextual_is_product_question and contextual_confidence >= 0.7:
                print(f"[Контекстный анализ] 🔄 Вопрос о товаре в контексте поиска → переопределение intent: {intent} → search_products")
                intent = 'search_products'
                # Пропускаем дальнейший анализ уточнений
                is_clarification = True
                clarification_confidence = contextual_confidence
                clarification_reason = contextual_reason
                clarifies_field = None
            else:
                # Fallback к старому анализатору
                print(f"\n[Анализ уточнений] 🤖 Анализирую, является ли запрос уточнением с помощью LLM...")
                is_clarification, clarification_confidence, clarification_reason, clarifies_field = await self.clarification_analyzer.analyze_clarification(
                    user_message, self.context
                )
            # Сохраняем для возможного использования в тестах
            self.last_clarification_confidence = clarification_confidence
            
            # Логика принятия решения на основе уверенности
            # 1. Высокая уверенность (>= 0.7) - автоматическое решение
            # 2. Средняя уверенность (0.4-0.7) - задать вопрос пользователю
            # 3. Низкая уверенность (< 0.4) - показать режим
            
            # Если контекстный анализ уже определил intent=search_products - пропускаем проверку
            if intent == 'search_products' and is_clarification:
                # Продолжаем обработку как search_products (уже установлено выше)
                print(f"\n[Контекст] 🔍 Обнаружен активный контекст поиска (контекстный анализ) → intent=search_products")
                print(f"[Контекст] 💡 Запрос '{user_message}' интерпретируется как уточнение характеристики товара")
                print(f"[Контекст] 💡 Причина: {clarification_reason}")
                print(f"[Контекст] 📊 Уверенность: {clarification_confidence:.2f}")
            elif clarification_confidence >= 0.7:
                # Высокая уверенность - автоматическое решение
                if is_clarification:
                    print(f"\n[Контекст] 🔍 Обнаружен активный контекст поиска → переопределение intent на search_products (уточнение)")
                    print(f"[Контекст] 💡 Запрос '{user_message}' интерпретируется как уточнение характеристики товара")
                    if clarifies_field:
                        print(f"[Контекст] 📌 Уточняется поле: {clarifies_field}")
                    print(f"[Контекст] 💡 Причина: {clarification_reason}")
                    print(f"[Контекст] 📊 Уверенность LLM: {clarification_confidence:.2f}")
                    print(f"[Контекст] 📋 Текущий контекст: {json.dumps({k: v for k, v in self.context.extracted_fields.items() if v}, ensure_ascii=False)}")
                    intent = 'search_products'
                    slots = {
                        "keywords": user_message.lower().strip(),
                        "item_name": None,
                        "price_min": None,
                        "price_max": None,
                        "color": None,
                        "limit": None
                    }
                else:
                    # Не уточнение при высокой уверенности
                    print(f"\n[Анализ уточнений] ❌ Запрос не является уточнением (confidence: {clarification_confidence:.2f})")
                    if clarification_reason:
                        print(f"[Анализ уточнений] 💡 {clarification_reason}")
                    mode_message = self._get_mode_message(intent)
                    suggestion = "Если вы хотите найти товар, пожалуйста, уточните, что именно вас интересует."
                    print(f"\n[Система] ℹ️  {mode_message}")
                    print(f"\n[Система] 💡 {suggestion}")
                    return {
                        "type": "non_search_mode",
                        "intent": intent,
                        "confidence": confidence,
                        "message": mode_message,
                        "suggestion": suggestion
                    }
            elif clarification_confidence >= 0.4:
                # Средняя уверенность - задаем вопрос пользователю
                print(f"\n[Анализ уточнений] ⚠️  Недостаточная уверенность для автоматического решения ({clarification_confidence:.2f})")
                print(f"[Анализ уточнений] 💡 Причина неуверенности: {clarification_reason}")
                
                # Генерируем уточняющий вопрос
                question_data = await self.question_generator.generate_question(
                    user_message, self.context, clarification_confidence
                )
                
                if question_data:
                    question = question_data.get('question', '')
                    question_type = question_data.get('question_type', 'product_clarification')
                    options = question_data.get('suggested_options')
                    
                    print(f"\n[Система] ❓ {question}")
                    if options:
                        print(f"[Система] 💡 Варианты ответа: {', '.join(options)}")
                    
                    # Сохраняем ожидаемый ответ в контекст
                    self.context.pending_clarification = {
                        "original_query": user_message,
                        "original_intent": intent,
                        "clarification_confidence": clarification_confidence,
                        "is_clarification": is_clarification,
                        "clarifies_field": clarifies_field,
                        "question_type": question_type
                    }
                    
                    return {
                        "type": "needs_user_clarification",
                        "question": question,
                        "question_type": question_type,
                        "suggested_options": options,
                        "original_query": user_message,
                        "context": self.context.extracted_fields.copy()
                    }
                else:
                    # Если не удалось сгенерировать вопрос - используем fallback решение
                    if is_clarification and self._has_fallback_clarification_markers(user_message):
                        print(f"\n[Контекст] 🔍 Использован fallback → переопределение intent на search_products")
                        intent = 'search_products'
                        slots = {
                            "keywords": user_message.lower().strip(),
                            "item_name": None,
                            "price_min": None,
                            "price_max": None,
                            "color": None,
                            "limit": None
                        }
                    else:
                        mode_message = self._get_mode_message(intent)
                        suggestion = "Если вы хотите найти товар, пожалуйста, уточните, что именно вас интересует."
                        print(f"\n[Система] ℹ️  {mode_message}")
                        print(f"\n[Система] 💡 {suggestion}")
                        return {
                            "type": "non_search_mode",
                            "intent": intent,
                            "confidence": confidence,
                            "message": mode_message,
                            "suggestion": suggestion
                        }
            else:
                # Низкая уверенность - показываем режим
                print(f"\n[Анализ уточнений] ❌ Низкая уверенность - запрос не является уточнением (confidence: {clarification_confidence:.2f})")
                if clarification_reason:
                    print(f"[Анализ уточнений] 💡 {clarification_reason}")
                mode_message = self._get_mode_message(intent)
                suggestion = "Если вы хотите найти товар, пожалуйста, уточните, что именно вас интересует."
                print(f"\n[Система] ℹ️  {mode_message}")
                print(f"\n[Система] 💡 {suggestion}")
                return {
                    "type": "non_search_mode",
                    "intent": intent,
                    "confidence": confidence,
                    "message": mode_message,
                    "suggestion": suggestion
                }
        
        # Если НЕ поиск товаров - проверяем, нужно ли сохранять контекст
        # C4: Если это явный запрос на list_sections или text_only с высокой уверенностью - НЕ переопределяем
        if intent != 'search_products':
            # C4: Если это list_sections или text_only с высокой уверенностью - не переопределяем контекстом
            if intent in ['list_sections', 'text_only'] and confidence >= 0.8:
                # Явный запрос на навигацию или информационный вопрос
                if intent == 'list_sections':
                    # Для list_sections - показываем режим
                    mode_message = self._get_mode_message(intent)
                    print(f"\n[Система] ℹ️  {mode_message}")
                    suggestion = "Контекст предыдущего поиска сохранен. После просмотра разделов вы можете вернуться к поиску товара."
                    print(f"\n[Система] 💡 {suggestion}")
                    return {
                        "type": "non_search_mode",
                        "intent": intent,
                        "confidence": confidence,
                        "message": mode_message,
                        "suggestion": suggestion
                    }
                elif intent == 'text_only':
                    # Для text_only - генерируем ответ через LLM (как в левом виджете)
                    print(f"\n[Система] 📝 Режим: Текстовый ответ → генерация ответа через LLM")
                    try:
                        ai_response = await self._generate_text_response(user_message)
                        if ai_response:
                            print(f"\n[Система] ✅ Ответ сгенерирован: {ai_response[:100]}...")
                            return {
                                "type": "text_response",
                                "intent": intent,
                                "confidence": confidence,
                                "message": ai_response,
                                "show_search_button": False
                            }
                        else:
                            # Fallback если генерация не удалась
                            mode_message = self._get_mode_message(intent)
                            suggestion = "Контекст предыдущего поиска сохранен. После получения информации вы можете вернуться к поиску товара."
                            return {
                                "type": "non_search_mode",
                                "intent": intent,
                                "confidence": confidence,
                                "message": mode_message,
                                "suggestion": suggestion
                            }
                    except Exception as e:
                        logger.error(f"Ошибка генерации текстового ответа: {e}")
                        # Fallback при ошибке
                        mode_message = self._get_mode_message(intent)
                        suggestion = "Контекст предыдущего поиска сохранен. После получения информации вы можете вернуться к поиску товара."
                        return {
                            "type": "non_search_mode",
                            "intent": intent,
                            "confidence": confidence,
                            "message": mode_message,
                            "suggestion": suggestion
                        }
                else:
                    suggestion = "Если вы хотите найти товар, пожалуйста, уточните, что именно вас интересует (например, назовите наименование или категорию товара)."
                    mode_message = self._get_mode_message(intent)
                    print(f"\n[Система] 💡 {suggestion}")
                    return {
                        "type": "non_search_mode",
                        "intent": intent,
                        "confidence": confidence,
                        "message": mode_message,
                        "suggestion": suggestion
                    }
            # Если уверенность низкая - проверяем контекст
            elif intent != 'search_products' and self.context.extracted_fields:
                # Продолжаем проверку контекста (логика ниже)
                pass
            else:
                # Нет активного контекста - показываем режим
                mode_message = self._get_mode_message(intent)
                print(f"\n[Система] ℹ️  {mode_message}")
                suggestion = "Если вы хотите найти товар, пожалуйста, уточните, что именно вас интересует (например, назовите наименование или категорию товара)."
                print(f"\n[Система] 💡 {suggestion}")
                return {
                    "type": "non_search_mode",
                    "intent": intent,
                    "confidence": confidence,
                    "message": mode_message,
                    "suggestion": suggestion
                }
        
        # ШАГ 2: Если search_products - извлекаем характеристики
        print(f"\n[Система] ✅ Режим: Поиск товаров → переход к извлечению характеристик")
        
        # ШАГ 2.0: КОНТЕКСТНЫЙ АНАЛИЗ (приоритетный подход)
        # Выполняем только если еще не выполнен (когда intent != 'search_products' контекстный анализ уже выполнен)
        if contextual_intent is None:
            print(f"\n[Контекстный анализ] 🤖 Анализирую запрос в контексте диалога...")
            contextual_analysis = await self.contextual_analyzer.analyze(
                current_query=user_message,
                context=self.context,
                conversation_history=self.context.get_recent_history(3)
            )
            # Сохраняем для тестов
            self.last_contextual_analysis = contextual_analysis
            
            # Извлекаем результаты контекстного анализа
            contextual_intent = contextual_analysis.get('intent', 'search_products')
            contextual_is_new = contextual_analysis.get('is_new_query', False)
            contextual_is_clarification = contextual_analysis.get('is_clarification', False)
            contextual_is_ambiguous = contextual_analysis.get('is_ambiguous', False)
            contextual_has_inheritance = contextual_analysis.get('has_inheritance', False)
            contextual_inherited_fields = contextual_analysis.get('inherited_fields') or []
            contextual_exclude_fields = contextual_analysis.get('exclude_fields') or []
            contextual_should_accumulate_exclude = contextual_analysis.get('should_accumulate_exclude', False)
            contextual_is_full_reset = contextual_analysis.get('is_full_reset', False)
            contextual_is_product_question = contextual_analysis.get('is_product_question', False)
            contextual_confidence = contextual_analysis.get('confidence', 0.5)
            contextual_reason = contextual_analysis.get('reason', 'Не указано')
        else:
            print(f"\n[Контекстный анализ] ✅ Контекстный анализ уже выполнен ранее")
        
        print(f"[Контекстный анализ] ─────────────────────────────")
        print(f"  Intent: {contextual_intent}")
        print(f"  Is new query: {contextual_is_new}")
        print(f"  Is clarification: {contextual_is_clarification}")
        print(f"  Is ambiguous: {contextual_is_ambiguous}")
        print(f"  Has inheritance: {contextual_has_inheritance}")
        print(f"  Confidence: {contextual_confidence:.2f}")
        print(f"  Reason: {contextual_reason}")
        
        # Если контекстный анализ показал другой intent - используем его (C9: вопросы после подтверждения)
        if contextual_intent != 'search_products' and contextual_intent != intent:
            # C9: Если это вопрос о товаре в контексте активного поиска - это уточнение, не text_only
            if contextual_is_product_question and self.context.extracted_fields:
                print(f"[Контекстный анализ] 🔄 Вопрос о товаре в контексте поиска → переопределение intent: {intent} → search_products")
                intent = 'search_products'
            # Но только если уверенность высокая
            elif contextual_confidence >= 0.7:
                print(f"[Контекстный анализ] 🔄 Переопределение intent: {intent} → {contextual_intent}")
                intent = contextual_intent
        
        # ОПТИМИЗАЦИЯ: Извлекаем характеристики один раз и переиспользуем результат
        print(f"\n[Извлечение] ⏳ Извлекаю характеристики...")
        extracted = await self.extractor.extract(user_message, None)  # Извлекаем без контекста
        
        # ШАГ 2.1: Используем контекстный анализ ПРИОРИТЕТНО, затем LLM как fallback
        print(f"\n[Анализ намерения] 🤖 Анализирую намерение запроса...")
        
        # Определяем user_lower для использования в проверках
        user_lower = user_message.lower()
        
        # C11: ПРИОРИТЕТНАЯ проверка на "такой же [товар]" ПЕРЕД контекстным анализом
        current_name = self.context.extracted_fields.get('name', '').lower().strip() if self.context.extracted_fields else ''
        new_name = extracted.get('name', '').lower().strip()
        name_changed = new_name and new_name != current_name and current_name
        has_inheritance_marker = any(marker in user_lower for marker in ['такой же', 'такая же', 'такое же', 'такие же'])
        
        # Если есть маркер "такой же" и извлечено название товара - принудительно новый запрос
        if has_inheritance_marker and new_name:
            print(f"\n[Анализ намерения] 🔄 ПРИОРИТЕТ: Маркер 'такой же' + новое название товара '{new_name}' → принудительно новый запрос")
            is_new_llm = True
            confidence_llm = 1.0
            reason_llm = f"Маркер наследования 'такой же' + новое название товара ({current_name or 'нет'} → {new_name})"
            contextual_is_clarification = False  # Переопределяем для последующих проверок
            name_changed = True  # Для использования в последующих проверках
        elif contextual_confidence >= 0.7:
            # Используем контекстный анализ, если уверенность высокая
            is_new_llm = contextual_is_new
            confidence_llm = contextual_confidence
            reason_llm = contextual_reason
            print(f"[Анализ намерения] ✅ Использован контекстный анализ (confidence: {confidence_llm:.2f})")
        else:
            # Fallback к старому анализатору
            is_new_llm, confidence_llm, reason_llm = await self.intent_analyzer.analyze(user_message, self.context)
            print(f"[Анализ намерения] ⚠️  Использован fallback анализатор (confidence: {confidence_llm:.2f})")
        
        # Сохраняем для тестов
        self.last_intent_analysis_confidence = confidence_llm
        self.last_is_new_query = is_new_llm
        
        # ШАГ 2.2: Дополнительная эвристическая проверка (как fallback)
        is_new_heuristic, reason_heuristic = self.extractor.is_new_query(user_message, extracted, self.context)
        
        # ШАГ 2.3: Проверка на явные маркеры нового запроса
        new_query_markers = ['еще ', 'еще хочу', 'еще нужен', 'также ', 'а также', 'плюс ', 'и еще ',
                            'другой товар', 'что-то другое', 'не это', 'не то', 'такой же', 'такая же',
                            'такое же', 'такие же', 'в том же стиле', 'в том же цвете', 'еще один']
        # Маркеры полной смены запроса (A13)
        full_reset_markers = ['нет, забыл', 'нет забыл', 'ошибся', 'не то', 'не это', 'неправильно', 
                            'не то что нужно', 'не то, что нужно', 'забыл', 'не то имел в виду']
        has_explicit_new_marker = any(marker in user_lower for marker in new_query_markers)
        has_full_reset_marker = any(marker in user_lower for marker in full_reset_markers)
        
        # ШАГ 2.4: Проверка наличия активного контекста
        has_active_context = bool(self.context.extracted_fields and len(self.context.extracted_fields) > 0)
        
        
        # ШАГ 2.5: Проверка семантической связи (A3) - используем контекстный анализ (приоритет)
        # Контекстный анализ уже определил, является ли запрос уточнением или новым запросом
        # Если это уточнение (is_clarification = True) и есть маркер "еще" - это семантически связанный запрос
        is_semantically_related = False
        if has_active_context and has_explicit_new_marker:
            # Используем контекстный анализ для определения семантической связи
            # НО: если есть маркер "такой же" + новое название - не считаем семантически связанным
            if contextual_is_clarification and contextual_confidence >= 0.7 and not (has_inheritance_marker and new_name):
                is_semantically_related = True
                print(f"\n[Контекст] 🔗 Семантическая связь обнаружена (контекстный анализ) → игнорируем маркер нового запроса")
            else:
                # ОПТИМИЗАЦИЯ: Используем уже извлеченные данные вместо повторного вызова extract()
                # Fallback: проверяем семантическую связь по occasion/purpose (старая логика)
                prev_occasion = self.context.extracted_fields.get('occasion', '')
                prev_purpose = self.context.extracted_fields.get('purpose', '')
                # Используем уже извлеченные данные (extracted) вместо повторного вызова
                curr_occasion = extracted.get('occasion', '')
                curr_purpose = extracted.get('purpose', '')
                
                # Простая проверка совпадения
                if (prev_occasion and curr_occasion and prev_occasion.lower() == curr_occasion.lower()) or \
                   (prev_purpose and curr_purpose and prev_purpose.lower() == curr_purpose.lower()):
                    is_semantically_related = True
                    print(f"\n[Контекст] 🔗 Семантическая связь обнаружена (fallback) → игнорируем маркер нового запроса")
        
        # Комбинированная логика с приоритетом уточнения при наличии контекста
        # По умолчанию считаем уточнением, если есть активный контекст и нет явных маркеров нового запроса
        # ИЛИ если запрос семантически связан (игнорируем маркеры)
        needs_clarification = False
        if has_active_context and (not has_explicit_new_marker or is_semantically_related):
            # Если есть контекст и нет явных маркеров - склоняемся к уточнению
            if confidence_llm >= 0.9 and is_new_llm:
                # Очень высокая уверенность LLM + эвристики - новый запрос
                is_new = True
                reason = reason_llm
                source = "LLM анализ (высокая уверенность)"
            elif is_new_heuristic and confidence_llm >= 0.8:
                # Эвристики + высокая уверенность LLM - новый запрос
                is_new = True
                reason = f"{reason_llm} (подтверждено эвристиками: {reason_heuristic})"
                source = "Комбинированный (LLM + эвристики)"
            elif 0.7 <= confidence_llm < 0.85 and is_new_llm:
                # Средняя уверенность LLM, считает новым, но есть контекст - уточняем у пользователя
                needs_clarification = True
                is_new = None  # Неопределенное состояние
                reason = f"Неясно: LLM считает новым запросом (confidence: {confidence_llm:.2f}), но есть активный контекст. Нужно уточнить у пользователя."
                source = "Требуется уточнение у пользователя"
            else:
                # По умолчанию - уточнение (приоритет контексту)
                is_new = False
                reason = f"Запрос логично дополняет предыдущий контекст. {reason_llm if not is_new_llm else 'LLM считает новым, но контекст указывает на уточнение'}"
                source = "Приоритет контексту (по умолчанию уточнение)"
        elif has_full_reset_marker:
            # Есть маркер полной смены запроса (A13) - полная очистка контекста
            is_new = True
            reason = f"Обнаружен маркер полной смены запроса: {[m for m in full_reset_markers if m in user_lower][0]}. {reason_llm}"
            source = "Маркер полной смены запроса"
        elif has_explicit_new_marker and not is_semantically_related:
            # Есть явные маркеры нового запроса и нет семантической связи - новый запрос
            # C11: Особый случай - "такой же [товар]" с новым названием товара = новый запрос с наследованием
            has_inheritance_marker = any(marker in user_lower for marker in ['такой же', 'такая же', 'такое же', 'такие же'])
            has_new_product_name = name_changed  # Извлечено новое имя товара, отличающееся от текущего
            if has_inheritance_marker and has_new_product_name:
                is_new = True
                reason = f"Обнаружен маркер наследования 'такой же' + новое название товара ({current_name or 'нет'} → {new_name})"
                source = "Маркер наследования + новый товар"
            else:
                is_new = True
                reason = f"Обнаружен явный маркер нового запроса. {reason_llm}"
                source = "Явный маркер нового запроса"
        elif confidence_llm >= 0.7:
            # Нет активного контекста или есть, но LLM очень уверена - используем результат LLM
            is_new = is_new_llm
            reason = reason_llm
            source = "LLM анализ"
        else:
            # Если LLM не уверена, комбинируем с эвристиками
            if confidence_llm >= 0.5:
                # LLM склоняется к одному результату, но не уверена - взвешиваем
                is_new = is_new_llm or is_new_heuristic
                reason = f"{reason_llm} (также: {reason_heuristic})"
            else:
                # LLM очень неуверена - полагаемся на эвристики
                is_new = is_new_heuristic
                reason = reason_heuristic
            source = "Комбинированный (LLM + эвристики)"
        
        # Если требуется уточнение у пользователя - задаем вопрос
        if needs_clarification:
            print(f"\n[Контекст] ❓ Требуется уточнение у пользователя")
            print(f"[Контекст] 💡 Источник: {source}")
            print(f"[Контекст] 💡 Причина: {reason}")
            
            # Формируем вопрос для уточнения
            context_summary = ", ".join([f"{k}: {v}" for k, v in self.context.extracted_fields.items() if v])
            question = f"Вы говорите о новом товаре или уточняете предыдущий запрос ({context_summary})?"
            
            print(f"\n[Система] ❓ {question}")
            self.context.pending_clarification = {
                "type": "new_query_clarification",
                "question": question,
                "extracted_fields": self.context.extracted_fields.copy()
            }
            
            return {
                "type": "needs_new_query_clarification",
                "extracted_fields": self.context.extracted_fields.copy(),
                "question": question,
                "message": question
            }
        
        if is_new:
            print(f"\n[Контекст] 🔄 Обнаружен НОВЫЙ запрос → очистка предыдущего контекста")
            print(f"[Контекст] 💡 Источник: {source}")
            print(f"[Контекст] 💡 Причина: {reason}")
            if confidence_llm >= 0.7:
                print(f"[Контекст] 📊 Уверенность LLM: {confidence_llm:.2f}")
            
            # ОПТИМИЗАЦИЯ: Наследование происходит ТОЛЬКО если есть явные маркеры наследования в запросе клиента
            # Если система определила новый запрос (новый товар) и нет явных маркеров - наследование НЕ происходит
            inheritance_markers = ['такой же', 'такая же', 'такое же', 'такие же', 
                                  'в том же', 'в той же', 'в том же стиле', 'в том же цвете',
                                  'такой же материал', 'такой же цвет', 'такой же стиль']
            user_lower = user_message.lower()
            has_explicit_inheritance_marker = any(marker in user_lower for marker in inheritance_markers)
            
            # Наследование происходит только если:
            # 1. Есть явные маркеры наследования в запросе клиента
            # 2. ИЛИ контекстный анализ определил наследование И есть явные маркеры (двойная проверка)
            should_inherit = has_explicit_inheritance_marker
            
            # Если контекстный анализ определил наследование, но нет явных маркеров - не наследуем
            if contextual_has_inheritance and contextual_confidence >= 0.7 and not has_explicit_inheritance_marker:
                print(f"[Контекст] ⚠️  Контекстный анализ определил наследование, но нет явных маркеров → наследование отменено")
                should_inherit = False
            
            # Характеристики, которые могут наследоваться (A5: убеждаемся, что color наследуется)
            # A5: Добавлены все наследуемые поля, включая exclude_*
            inheritable_fields = ['color', 'style', 'material', 'room', 'occasion', 'purpose']
            
            # Используем список наследуемых полей из контекстного анализа, если он есть
            if contextual_has_inheritance and contextual_inherited_fields:
                inheritable_fields = contextual_inherited_fields
            
            if should_inherit and self.context.extracted_fields:
                # Сохраняем наследуемые характеристики (A5: включая color)
                inherited = {k: v for k, v in self.context.extracted_fields.items() 
                           if k in inheritable_fields and v and v.strip()}
                # Также сохраняем exclude_* поля при наследовании (A5)
                inherited_excludes = {k: v for k, v in self.context.extracted_fields.items() 
                                     if k.startswith('exclude_') and v and v.strip()}
                print(f"\n[Контекст] 🔄 Наследование характеристик: {json.dumps(inherited, ensure_ascii=False)}")
                if inherited_excludes:
                    print(f"[Контекст] 🔄 Наследование исключений: {json.dumps(inherited_excludes, ensure_ascii=False)}")
                self.context.clear()
                # Восстанавливаем наследуемые характеристики (A5: color должен сохраниться)
                # ВАЖНО: Обновляем перед извлечением, чтобы они не были перезаписаны
                self.context.extracted_fields.update(inherited)
                self.context.extracted_fields.update(inherited_excludes)
            else:
                # Проверяем, нужно ли полное сброс (из контекстного анализа)
                if contextual_is_full_reset:
                    print(f"\n[Контекст] 🔄 Полная очистка контекста (контекстный анализ)")
                self.context.clear()
            
            # Извлекаем заново (характеристики могут быть унаследованы)
            extracted = await self.extractor.extract(user_message, self.context)
            
            # A5: После извлечения проверяем, что наследуемые поля не потерялись
            # Если name изменился, но наследуемые поля должны сохраниться
            # C5: ВАЖНО: Если поле было извлечено из нового запроса - оно перезаписывает наследуемое значение
            if should_inherit and inherited:
                # Восстанавливаем наследуемые поля, если они были потеряны при извлечении
                for key, value in inherited.items():
                    # C5: Если поле было извлечено из нового запроса - не восстанавливаем наследуемое значение
                    if extracted.get(key) and extracted[key].strip():
                        print(f"[Контекст] 🔄 Поле {key} извлечено из нового запроса: '{extracted[key]}' → перезаписывает наследуемое '{value}'")
                        continue
                    # Если поле не было извлечено - сохраняем наследуемое значение
                    if key not in self.context.extracted_fields or not self.context.extracted_fields.get(key):
                        self.context.extracted_fields[key] = value
                        print(f"[Контекст] 🔄 Восстановлено наследуемое поле: {key} = {value}")
        else:
            print(f"\n[Контекст] 📝 Обнаружено УТОЧНЕНИЕ → извлечение с учетом контекста")
            print(f"[Контекст] 💡 Источник: {source}")
            print(f"[Контекст] 💡 Причина: {reason}")
            if confidence_llm >= 0.7:
                print(f"[Контекст] 📊 Уверенность LLM: {confidence_llm:.2f}")
            # Извлекаем с контекстом для уточнения
            extracted = await self.extractor.extract(user_message, self.context)
        
        # Обновляем контекст
        # Нормализуем запрос для проверки отрицаний
        normalized_query = normalize_text(user_message)
        has_negation_in_query = any(word in normalized_query for word in [
            'не', 'нет', 'не хочу', 'не нужен', 'не нужна', 'не нужно',
            'вместо', 'а ', 'но не', 'кроме', 'исключая', 'только не'
        ])
        
        # Если есть отрицания или пустые поля в извлеченных данных - удаляем их из контекста
        # exclude_* поля обрабатываются автоматически в update() - они сохраняются отдельно
        # C10: design_details и features при отрицании удаляются, а не добавляются в exclude_*
        # C10: purpose и occasion НЕ удаляются, если они не были явно отрицаны (сохраняются между шагами)
        should_remove_empty = has_negation_in_query or any(
            key in extracted and not (extracted[key] and extracted[key].strip()) and key in self.context.extracted_fields
            for key in ['color', 'material', 'size', 'style', 'room', 'collection', 'design_details', 'features']
            # Исключаем 'purpose' и 'occasion' из списка полей для удаления (C10)
        )
        
        # C10: Если design_details отрицается, удаляем его, а не добавляем в exclude_*
        if 'design_details' in extracted and not (extracted['design_details'] and extracted['design_details'].strip()):
            if 'design_details' in self.context.extracted_fields:
                # Удаляем design_details из контекста при отрицании
                print(f"[Контекст] 🗑️  Удаление design_details при отрицании (C10)")
                should_remove_empty = True
        
        # C10: Сохраняем purpose и occasion из контекста, если они не были извлечены заново
        # (они должны сохраняться между шагами диалога)
        # ВАЖНО: Сохраняем ТОЛЬКО если новое значение действительно не было извлечено
        # НЕ сохраняем, если LLM извлек новое значение (даже если оно неправильное - это будет исправлено в update)
        preserved_purpose = None
        preserved_occasion = None
        
        # Проверяем, было ли извлечено новое значение purpose
        extracted_purpose = extracted.get('purpose', '').strip()
        if not extracted_purpose:
            # Если purpose не был извлечен - сохраняем из контекста
            preserved_purpose = self.context.extracted_fields.get('purpose', '').strip()
            if preserved_purpose:
                print(f"[Контекст] 📌 Сохранение purpose из контекста: '{preserved_purpose}' (C10)")
                extracted['purpose'] = preserved_purpose
        
        # Проверяем, было ли извлечено новое значение occasion
        # СНАЧАЛА проверяем запрос на наличие конкретных поводов (даже если occasion уже извлечен)
        query_lower = user_message.lower().strip()
        specific_occasions_map = {
            'свадьб': 'свадьба',
            'день рождения': 'день рождения',
            'др': 'день рождения',
            'годовщин': 'годовщина',
            'юбилей': 'юбилей',
            'именин': 'именины',
            'торжеств': 'торжество'
        }
        
        detected_occasion = None
        for key, value in specific_occasions_map.items():
            if key in query_lower:
                detected_occasion = value
                print(f"[Контекст] 🔍 Обнаружен повод в запросе: '{detected_occasion}' (ключ: '{key}')")
                break
        
        extracted_occasion = extracted.get('occasion', '').strip()
        print(f"[Контекст] 🔍 Извлеченный occasion: '{extracted_occasion}', обнаруженный: '{detected_occasion}'")
        
        # Если в запросе обнаружен конкретный повод, используем его (даже если LLM извлек что-то другое)
        if detected_occasion:
            if extracted_occasion != detected_occasion:
                print(f"[Контекст] 🔧 Исправление: запрос содержит '{detected_occasion}', но извлечено '{extracted_occasion}' → исправляем на '{detected_occasion}'")
                extracted['occasion'] = detected_occasion
            else:
                print(f"[Контекст] ✓ occasion уже корректен: '{extracted_occasion}'")
        elif not extracted_occasion:
            # Если occasion не был извлечен и не обнаружен в запросе - сохраняем из контекста
            preserved_occasion = self.context.extracted_fields.get('occasion', '').strip()
            if preserved_occasion:
                print(f"[Контекст] 📌 Сохранение occasion из контекста: '{preserved_occasion}' (C10)")
                extracted['occasion'] = preserved_occasion
        
        # Обновляем контекст (exclude_* поля обрабатываются автоматически в update())
        # Используем контекстный анализ для накопления exclude_* полей (C2)
        if contextual_should_accumulate_exclude and contextual_exclude_fields:
            # Накопление exclude_* полей из контекстного анализа
            for exclude_field in contextual_exclude_fields:
                base_field = exclude_field.replace('exclude_', '')
                current_exclude = self.context.extracted_fields.get(exclude_field, '')
                new_exclude = extracted.get(exclude_field, '')
                current_value = self.context.extracted_fields.get(base_field, '')
                
                # Если изменяется характеристика (например, цвет меняется с "красный" на "синий")
                # и уже есть exclude_* - нужно добавить предыдущее значение в exclude_*
                if current_value and current_value.strip() and base_field in extracted and extracted[base_field] and extracted[base_field].strip():
                    # Если значение изменилось - добавляем предыдущее в exclude_*
                    if current_value.strip() != extracted[base_field].strip():
                        if current_exclude and current_exclude.strip():
                            # Проверяем, не дублируется ли значение
                            current_list = [x.strip() for x in current_exclude.split(',')]
                            if current_value.strip() not in current_list:
                                current_list.append(current_value.strip())
                            extracted[exclude_field] = ', '.join(current_list)
                        else:
                            # Первое исключение
                            extracted[exclude_field] = current_value.strip()
                
                # Также добавляем новое значение из extracted, если оно есть
                if new_exclude and new_exclude.strip():
                    if exclude_field in extracted and extracted[exclude_field]:
                        # Объединяем существующее и новое
                        existing_list = [x.strip() for x in extracted[exclude_field].split(',')]
                        new_list = [x.strip() for x in new_exclude.split(',')]
                        combined = list(set(existing_list + new_list))  # Убираем дубликаты
                        extracted[exclude_field] = ', '.join(combined)
                    else:
                        extracted[exclude_field] = new_exclude
        
        # C2: Дополнительная логика накопления при изменении характеристик
        # Если характеристика изменяется, а в exclude_* уже есть значения - добавляем предыдущее значение
        for field_name in ['color', 'material', 'size', 'style', 'room', 'purpose']:
            exclude_field = f'exclude_{field_name}'
            current_value = self.context.extracted_fields.get(field_name, '')
            new_value = extracted.get(field_name, '')
            
            # C2: Если значение изменилось (не пустое и не совпадает)
            # ИЛИ если новое значение есть, а текущее тоже было - это изменение
            if current_value and current_value.strip():
                # Если есть новое значение и оно отличается от текущего
                if new_value and new_value.strip() and current_value.strip() != new_value.strip():
                    # Значение изменилось - добавляем предыдущее в exclude_*
                    current_exclude = self.context.extracted_fields.get(exclude_field, '')
                    if current_exclude and current_exclude.strip():
                        # Проверяем, не дублируется ли значение
                        exclude_list = [x.strip() for x in current_exclude.split(',')]
                        if current_value.strip() not in exclude_list:
                            exclude_list.append(current_value.strip())
                            extracted[exclude_field] = ', '.join(exclude_list)
                            print(f"[C2] Накопление exclude_{field_name}: добавлен '{current_value.strip()}' → '{exclude_list}'")
                    else:
                        # Первое исключение
                        extracted[exclude_field] = current_value.strip()
                        print(f"[C2] Первое исключение exclude_{field_name}: '{current_value.strip()}'")
                # C2: Если новое значение пустое, но текущее было - это тоже может быть отрицание
                elif not new_value or not new_value.strip():
                    # Если в extracted нет поля, но оно было в контексте - возможно отрицание
                    # Но это обрабатывается отдельно через remove_empty
                    pass
        
        await self.context.update(extracted, remove_empty=should_remove_empty, extractor=self.extractor)
        
        print(f"\n[Извлечение] Извлеченные поля из текущего запроса:")
        print(self._format_extracted_fields(extracted))
        
        if is_new:
            print(f"\n[Контекст] ✨ Новый контекст (после очистки):")
            # Если это новый запрос, сбрасываем флаг завершения поиска
            self.context.search_completed = False
        else:
            print(f"\n[Контекст] 📋 Накопленные поля (с учетом предыдущего контекста):")
        print(self._format_extracted_fields(self.context.extracted_fields))
        
        # ПРОВЕРКА: Если поиск был завершен ранее, предлагаем уточнить характеристики
        if self.context.search_completed:
            print(f"\n[Система] ℹ️  Поиск был завершен ранее → предлагаем уточнить характеристики")
            question = self.extractor.generate_post_search_clarification_question(self.context.extracted_fields)
            print(f"\n[Система] ❓ {question}")
            self.context.questions_asked.append(question)
            # Сбрасываем флаг, чтобы после ответа можно было снова выполнить поиск
            self.context.search_completed = False
            return {
                "type": "needs_characteristics_clarification",
                "extracted_fields": self.context.extracted_fields.copy(),
                "question": question,
                "message": "После результата поиска предлагаем уточнить характеристики"
            }
        
        # НОВАЯ СХЕМА ДИАЛОГА (согласно требованиям пользователя):
        # Проверка: если распознан name - показываем подтверждение с перечнем полей
        has_name = self.context.has_name()
        has_name_or_category = self.context.has_name_or_category()
        has_characteristics = self.context.has_characteristics()
        
        # ДОПОЛНИТЕЛЬНАЯ ПРОВЕРКА: Неоднозначные/расплывчатые запросы всегда требуют вопроса (A2, A14)
        # ВАЖНО: Проверяем ПЕРЕД показом подтверждения, даже если есть name (A2, A14)
        # Используем контекстный анализ для определения расплывчатости (приоритет)
        is_ambiguous = contextual_is_ambiguous if contextual_confidence >= 0.7 else False
        
        # Fallback к эвристикам, если контекстный анализ не уверен
        if not is_ambiguous and contextual_confidence < 0.7:
            ambiguous_phrases = ['что-то', 'что-нибудь', 'что то', 'что нибудь', 'какой-то', 'какой то', 
                                'что-то красивое', 'что-то хорошее', 'что-то интересное', 'что-то еще',
                                'что-то элегантное', 'что-то стильное', 'что-то еще красивое',
                                'что-то элегантное и стильное']  # A2: добавлено
            user_lower = user_message.lower()
            is_ambiguous = any(phrase in user_lower for phrase in ambiguous_phrases)
            
            # Дополнительная проверка: "что-то" + прилагательное (элегантное, стильное, красивое и т.д.)
            if not is_ambiguous and 'что-то' in user_lower:
                # A2: Улучшенный regex для прилагательных после "что-то"
                import re
                # Проверяем: "что-то" + прилагательное (любое, не только на -ое)
                if re.search(r'что-то\s+(\w+ое|\w+ая|\w+ое|\w+ые|\w+ий|\w+ая|\w+ее)\s*(и\s+(\w+ое|\w+ая|\w+ое|\w+ые|\w+ий|\w+ая|\w+ее))?', user_lower):
                    is_ambiguous = True
                # A14: Проверка "что-то еще" + прилагательное (после множественных уточнений)
                if 'что-то еще' in user_lower or 'что-то ещё' in user_lower:
                    # Если после "что-то еще" есть прилагательное - всегда расплывчато
                    if re.search(r'что-то\s+(еще|ещё)\s+\w+', user_lower):
                        is_ambiguous = True
        
        # Проверяем расплывчатость даже при наличии name/category (A2, A14)
        if is_ambiguous and (self.context.extracted_fields or has_name_or_category):
            # Расплывчатый запрос при наличии контекста - всегда задаем вопрос (ПЕРЕД показом подтверждения)
            print(f"\n[Система] ⚠️  Обнаружен расплывчатый запрос → требуется уточнение")
            question_data = await self.question_generator.generate_question(
                user_message, self.context, 0.5  # Низкий confidence для принудительного вопроса
            )
            if question_data:
                question = question_data.get('question', '')
                question_type = question_data.get('question_type', 'product_clarification')
                options = question_data.get('suggested_options')
                
                print(f"\n[Система] ❓ {question}")
                if options:
                    print(f"[Система] 💡 Варианты ответа: {', '.join(options)}")
                
                self.context.pending_clarification = {
                    "original_query": user_message,
                    "original_intent": intent,
                    "clarification_confidence": 0.5,
                    "is_clarification": True,
                    "clarifies_field": None,
                    "question_type": question_type
                }
                
                return {
                    "type": "needs_user_clarification",
                    "question": question,
                    "question_type": question_type,
                    "suggested_options": options,
                    "original_query": user_message,
                    "context": self.context.extracted_fields.copy()
                }
        
        # Если распознан name - показываем подтверждение с перечнем полей
        # НО: если запрос расплывчатый (A2) - задаем вопрос вместо подтверждения (уже проверено выше)
        if has_name and not self.context.pending_clarification and not is_ambiguous:
            print(f"\n[Система] ✅ Распознан name → показываем подтверждение с перечнем полей")
            confirmation_message = self.extractor.generate_name_confirmation_message(self.context.extracted_fields)
            print(f"\n[Система] 💬 {confirmation_message}")
            
            self.context.pending_clarification = {
                "type": "name_confirmation",
                "extracted_fields": self.context.extracted_fields.copy(),
                "question_type": "name_confirmation"
            }
            
            return {
                "type": "name_confirmation",
                "message": confirmation_message,
                "extracted_fields": self.context.extracted_fields.copy(),
                "suggested_options": ["Да, все верно", "Хочу изменить", "Хочу добавить"]
            }
        
        # 2. Если name и category не распознаны - предлагаем уточнить запрос
        if not has_name_or_category:
            # Шаг 2: name и category не распознаны → предлагаем уточнить запрос
            print(f"\n[Система] ⚠️  Не распознаны name и category → предлагаем уточнить запрос")
            question = self.extractor.generate_query_clarification_question(self.context.extracted_fields)
            if question:
                print(f"\n[Система] ❓ {question}")
                self.context.questions_asked.append(question)
                self.context.pending_clarification = {
                    "original_query": user_message,
                    "original_intent": intent,
                    "clarification_type": "query_clarification",  # Уточнение запроса
                    "question_type": "query_clarification"
                }
                return {
                    "type": "needs_query_clarification",
                    "extracted_fields": self.context.extracted_fields.copy(),
                    "question": question,
                    "message": "Требуется уточнение наименования или категории товара"
                }
            else:
                # Если даже вопроса нет - всё равно готовимся к поиску с тем, что есть
                print(f"\n[Система] ⚠️  Не удалось сгенерировать вопрос, но переходим к поиску с имеющимися данными")
        
        # 3. Если name и/или category распознано, но нет характеристик - предлагаем уточнить характеристики
        elif has_name_or_category and not has_characteristics:
            # Шаг 3: есть name/category, но нет характеристик → предлагаем уточнить характеристики
            print(f"\n[Система] ⚠️  Распознаны name/category, но нет характеристик → предлагаем уточнить характеристики")
            question = self.extractor.generate_characteristics_clarification_question(self.context.extracted_fields)
            if question:
                print(f"\n[Система] ❓ {question}")
                self.context.questions_asked.append(question)
                self.context.pending_clarification = {
                    "original_query": user_message,
                    "original_intent": intent,
                    "clarification_type": "characteristics_clarification",  # Уточнение характеристик
                    "question_type": "characteristics_clarification"
                }
                return {
                    "type": "needs_characteristics_clarification",
                    "extracted_fields": self.context.extracted_fields.copy(),
                    "question": question,
                    "message": "Требуется уточнение характеристик товара"
                }
            else:
                # Если вопроса нет - готовимся к поиску
                print(f"\n[Система] ⚠️  Не удалось сгенерировать вопрос, но переходим к поиску")
        
        # 4-5. Если при уточнении name не распознано - подбираем по category или другим полям
        # Если есть уточнения - подбираем товар (готовы к поиску)
        
        # Проверяем, нужны ли дополнительные уточнения (старая логика как fallback)
        needs_clarification = self.extractor.needs_clarification(self.context.extracted_fields)
        
        if needs_clarification:
            question = self.extractor.generate_clarification_question(self.context.extracted_fields)
            if question:
                print(f"\n[Система] ⚠️  Нужны дополнительные уточнения")
                print(f"[Система] ❓ {question}")
                self.context.questions_asked.append(question)
                return {
                    "type": "needs_clarification",
                    "extracted_fields": self.context.extracted_fields.copy(),
                    "question": question
                }
        
        # Готовы к поиску (есть name/category или другие поля для поиска)
        print(f"\n[Система] ✅ Достаточно данных для поиска")
        print(f"[Система] 📋 Структурированный запрос для поиска:")
        print(f"  {json.dumps(self.context.extracted_fields, ensure_ascii=False, indent=2)}")
        
        # Отмечаем, что поиск готов к выполнению (но не завершен, т.к. еще не выполнен)
        # После выполнения поиска будет установлен флаг search_completed = True
        
        return {
            "type": "ready_for_search",
            "extracted_fields": self.context.extracted_fields.copy()
        }
    
    def _get_input_with_tab_support(self) -> str:
        """
        Получить ввод с поддержкой Tab (Windows)
        Использует стандартный input() для надежной работы с кириллицей
        Tab можно ввести как команду 'search' или использовать реальный Tab (если поддерживается)
        
        Returns:
            Строка ввода или '\t' если нажат Tab (через команду 'search')
        """
        import sys
        import os
        
        # Устанавливаем кодировку консоли на UTF-8 для Windows
        if sys.platform == 'win32':
            try:
                # Устанавливаем кодовую страницу на UTF-8
                os.system('chcp 65001 >nul 2>&1')
                # Настраиваем стандартные потоки для UTF-8
                if hasattr(sys.stdin, 'reconfigure'):
                    try:
                        sys.stdin.reconfigure(encoding='utf-8', errors='replace')
                    except:
                        pass
                if hasattr(sys.stdout, 'reconfigure'):
                    try:
                        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
                    except:
                        pass
            except:
                pass
        
        # Используем стандартный input() - это самый надежный способ для кириллицы в Windows
        # После chcp 65001 input() корректно обрабатывает UTF-8
        print("\n🔤 Введите запрос (Tab или 'search' для поиска): ", end='', flush=True)
        
        try:
            user_input = input().strip()
        except (EOFError, KeyboardInterrupt):
            raise
        
        # Проверяем команды
        if user_input.lower() == 'search' or user_input == '\t':
            return '\t'
        
        return user_input
    
    async def _execute_search_interactive(self, limit: int = 5):
        """Выполнить поиск в интерактивном режиме"""
        # Проверяем, есть ли хотя бы минимальные характеристики
        if not self.context.extracted_fields:
            print("\n⚠️  Нет извлеченных характеристик для поиска")
            print("   Продолжите диалог для извлечения характеристик")
            return
        
        # Показываем текущие характеристики
        print("\n" + "="*80)
        print("🔍 ЗАПУСК ПОИСКА")
        print("="*80)
        print("Текущие характеристики:")
        print(self._format_extracted_fields(self.context.extracted_fields))
        print("="*80)
        
        # Подтверждение (опционально, можно пропустить)
        if self.context.pending_clarification:
            print("\n⚠️  Внимание: поиск будет выполнен с текущими характеристиками")
            print("   (Система запросила уточнение, но поиск выполняется с имеющимися данными)")
        
        # Выполняем поиск
        print("\n⏳ Выполняю поиск товаров...")
        try:
            search_results = await self.perform_search(
                self.context.extracted_fields,
                limit=limit
            )
            
            if not search_results:
                print("\n❌ Ошибка при выполнении поиска")
                return
            
            # Форматированный вывод
            formatted_output = self.format_search_results_for_terminal(search_results)
            print(formatted_output)
            
            # Сохраняем последние результаты для возможного сохранения
            self._last_search_results = {
                'user_query': self._last_user_query or '',
                'extracted_fields': self.context.extracted_fields.copy(),
                'search_results': search_results
            }
            
            # Автоматическое сохранение после каждого поиска
            output_path = await self.save_search_results_to_file_async(
                user_query=self._last_user_query or '',
                extracted_fields=self.context.extracted_fields.copy(),
                search_results=search_results
            )
            print(f"\n💾 Результаты автоматически сохранены: {output_path}")
            
            # Отмечаем, что поиск выполнен
            self.mark_search_completed()
            
        except Exception as e:
            print(f"\n❌ Ошибка при выполнении поиска: {e}")
            logger.error(f"Ошибка поиска: {e}", exc_info=True)
    
    async def _process_user_input(self, user_input: str):
        """Обработать ввод пользователя (ответ или новый запрос)"""
        # Сохраняем последний запрос пользователя
        self._last_user_query = user_input
        
        # Если есть pending_clarification - обрабатываем как ответ
        if self.context.pending_clarification:
            print(f"\n[Обработка] 📝 Обрабатываю ответ на вопрос системы...")
            result = await self.process_message(user_input)
            
            # Показываем результат обработки
            self._show_processing_result(result)
        else:
            # Новый запрос
            result = await self.process_message(user_input)
            self._show_processing_result(result)
    
    def _show_processing_result(self, result: Dict[str, Any]):
        """Показать результат обработки запроса"""
        result_type = result.get("type", "unknown")
        
        if result_type == "ready_for_search":
            print("\n✅ Готово к поиску!")
            print("   Нажмите Tab или введите 'search' для запуска поиска")
            print("   Или продолжите уточнение характеристик")
        elif result_type in ["needs_clarification", "needs_query_clarification", 
                             "needs_characteristics_clarification"]:
            question = result.get("question", "")
            print(f"\n❓ {question}")
            print("   Введите ответ для уточнения")
            print("   Или нажмите Tab для поиска с текущими характеристиками")
        elif result_type in ["name_confirmation", "characteristics_confirmation"]:
            message = result.get("message", "")
            print(f"\n💬 {message}")
            print("   Введите ответ (Да/Нет/Изменить)")
            print("   Или нажмите Tab для поиска с текущими характеристиками")
        else:
            # text_only, navigate и т.д.
            pass
    
    async def run_interactive(self, search_limit: int = 5):
        """Запустить интерактивный режим с поддержкой Tab для поиска"""
        print(f"\n{'='*80}")
        print("🤖 ДИАЛОГОВОЕ ИЗВЛЕЧЕНИЕ С ПОИСКОМ ТОВАРОВ")
        print(f"{'='*80}")
        print("\nКоманды:")
        print("  - Введите запрос для извлечения характеристик")
        print("  - Введите ответ на вопрос системы (для уточнения)")
        print("  - Нажмите Tab для запуска поиска (в любой момент, если есть характеристики)")
        print("  - 'clear' - очистить контекст диалога")
        print("  - 'context' - показать текущий контекст")
        print("  - 'search' - запустить поиск вручную")
        print("  - 'quit' или 'exit' - выйти")
        print(f"{'='*80}\n")
        
        while True:
            try:
                # Получаем ввод с поддержкой Tab
                user_input = self._get_input_with_tab_support()
                
                if not user_input:
                    continue
                
                # Обработка специальных команд
                if user_input.lower() in ['quit', 'exit', 'выход']:
                    print("\n👋 До свидания!")
                    break
                elif user_input.lower() == 'clear':
                    self.context.clear()
                    self._last_search_results = None
                    self._last_user_query = None
                    print("\n✅ Контекст очищен")
                elif user_input.lower() == 'context':
                    self._show_context()
                elif user_input.lower() == 'search' or user_input == '\t':
                    # Tab или команда 'search' - запуск поиска
                    await self._execute_search_interactive(limit=search_limit)
                else:
                    # Обычный ввод - обработка как ответ/запрос
                    await self._process_user_input(user_input)
            
            except KeyboardInterrupt:
                print("\n\n👋 До свидания!")
                break
            except Exception as e:
                logger.error(f"Ошибка: {e}")
                import traceback
                traceback.print_exc()
    
    def _show_context(self):
        """Показать текущий контекст с подсказками"""
        print(f"\n{'='*80}")
        print("📋 ТЕКУЩИЙ КОНТЕКСТ")
        print("="*80)
        
        if self.context.extracted_fields:
            print("\nИзвлеченные характеристики:")
            print(self._format_extracted_fields(self.context.extracted_fields))
        else:
            print("\n⚠️  Нет извлеченных характеристик")
        
        if self.context.pending_clarification:
            pending_type = self.context.pending_clarification.get('type', 'unknown')
            print(f"\n⏳ Ожидается ответ на: {pending_type}")
            if 'question' in self.context.pending_clarification:
                print(f"   Вопрос: {self.context.pending_clarification['question']}")
            elif 'message' in self.context.pending_clarification:
                print(f"   Сообщение: {self.context.pending_clarification['message']}")
        
        print("\n" + "="*80)
        print("💡 Подсказки:")
        if self.context.extracted_fields:
            print("   - Нажмите Tab для запуска поиска с текущими характеристиками")
        if self.context.pending_clarification:
            print("   - Введите ответ для уточнения характеристик")
        print("   - Введите 'clear' для очистки контекста")
        print("="*80)


async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(
        description="Тест диалогового извлечения с классификацией и поиском товаров"
    )
    parser.add_argument(
        '--query', '-q',
        type=str,
        help='Одиночный запрос для тестирования'
    )
    parser.add_argument(
        '--file', '-f',
        type=str,
        help='Путь к JSON-файлу со списком запросов (массив строк) для пакетного запуска'
    )
    parser.add_argument(
        '--output', '-o',
        type=str,
        help='Путь к JSON-файлу для сохранения результатов пакетного запуска'
    )
    parser.add_argument(
        '--keep-context',
        action='store_true',
        help='Сохранять контекст между строками файла (эмуляция одного диалога)'
    )
    parser.add_argument(
        '--auto-search',
        action='store_true',
        help='Автоматически выполнять поиск при ready_for_search (для пакетного режима)'
    )
    parser.add_argument(
        '--search-limit',
        type=int,
        default=5,
        help='Количество результатов поиска (по умолчанию: 5)'
    )
    
    args = parser.parse_args()
    
    tester = DialogTester()
    
    if args.query:
        # Одиночный запрос
        await tester.process_message(args.query)
    elif args.file:
        # Пакетный режим
        input_path = Path(args.file)
        if not input_path.exists():
            logger.error(f"Файл не найден: {input_path}")
            return
        try:
            with open(input_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if not isinstance(data, list):
                logger.error('Ожидается JSON-массив строк (вопросов)')
                return
            
            # Определяем выходной файл
            if args.output:
                output_file = args.output
            else:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                results_dir = Path("scripts/results")
                results_dir.mkdir(exist_ok=True)
                output_file = str(results_dir / f"batch_search_results_{timestamp}.json")
            
            results: List[Dict[str, Any]] = []
            
            # При необходимости сбрасываем контекст между строками
            for idx, query in enumerate(data, start=1):
                if not isinstance(query, str):
                    logger.warning(f"Пропуск записи #{idx}: ожидается строка")
                    continue
                print(f"\n\n===== [BATCH] #{idx} =====")
                if not args.keep_context:
                    tester.context.clear()
                
                # Обработка запроса
                res = await tester.process_message(query)
                
                # Автоматический поиск, если готово
                search_result_data = None
                if args.auto_search and res.get("type") == "ready_for_search":
                    print(f"\n[ПОИСК] #{idx} Выполняю поиск...")
                    search_results = await tester.perform_search(
                        res["extracted_fields"],
                        limit=args.search_limit
                    )
                    
                    if search_results:
                        # Форматируем результаты для файла
                        search_result_data = await tester.format_search_results_for_file(
                            user_query=query,
                            extracted_fields=res["extracted_fields"],
                            search_results=search_results
                        )
                        
                        # Сохраняем в общий файл (append)
                        await tester.save_search_results_to_file_async(
                            user_query=query,
                            extracted_fields=res["extracted_fields"],
                            search_results=search_results,
                            output_file=output_file,
                            append=True
                        )
                
                # Сохраняем результаты обработки
                result_entry = {
                    "index": idx,
                    "query": query,
                    "extraction_result": res,
                    "context": tester.context.extracted_fields.copy(),
                    "last_intent_confidence": tester.last_intent_analysis_confidence,
                    "last_is_new_query": tester.last_is_new_query,
                    "search_result": search_result_data
                }
                results.append(result_entry)
            
            print(f"\n✅ Пакетная обработка завершена. Результаты поиска сохранены в: {output_file}")
            
            # Дополнительно сохраняем результаты извлечения (если нужно)
            if args.output and not args.auto_search:
                out_path = Path(args.output)
                with open(out_path, 'w', encoding='utf-8') as f:
                    json.dump(results, f, ensure_ascii=False, indent=2)
                print(f"✅ Результаты извлечения сохранены: {out_path}")
            elif not args.auto_search:
                print(json.dumps(results, ensure_ascii=False, indent=2))
        except Exception as e:
            logger.error(f"Ошибка пакетного запуска: {e}")
            import traceback
            traceback.print_exc()
    else:
        # Интерактивный режим
        await tester.run_interactive(search_limit=args.search_limit)


if __name__ == "__main__":
    asyncio.run(main())

