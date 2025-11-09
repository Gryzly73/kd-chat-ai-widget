#!/usr/bin/env python3
"""
Модуль для нормализации текста, обработки синонимов и опечаток.
"""

from typing import Dict, List, Set, Optional
from difflib import SequenceMatcher

# Словарь синонимов для частых характеристик
SYNONYMS_DICT: Dict[str, List[str]] = {
    # Пол/возраст
    'мужская': ['мужской', 'для мужчин', 'мужские', 'мужская'],
    'женская': ['женский', 'для женщин', 'женские', 'женская'],
    'детская': ['детский', 'для детей', 'детские', 'детская'],
    'взрослая': ['взрослый', 'для взрослых', 'взрослые', 'взрослая'],
    
    # Цвета (основные)
    'белый': ['белая', 'белое', 'белые', 'белый'],
    'красный': ['красная', 'красное', 'красные', 'красный'],
    'синий': ['синяя', 'синее', 'синие', 'синий'],
    'черный': ['черная', 'черное', 'черные', 'черный'],
    'зеленый': ['зеленая', 'зеленое', 'зеленые', 'зеленый'],
    'желтый': ['желтая', 'желтое', 'желтые', 'желтый'],
    'бежевый': ['бежевая', 'бежевое', 'бежевые', 'бежевый'],
    
    # Материалы
    'хлопок': ['хлопковый', 'хлопчатобумажный', 'хлопок'],
    'дерево': ['деревянный', 'из дерева', 'дерево'],
    'фарфор': ['фарфоровый', 'из фарфора', 'фарфор'],
    'стекло': ['стеклянный', 'из стекла', 'стекло'],
    'лен': ['льняной', 'из льна', 'лен'],
    
    # Размеры
    'большой': ['большая', 'большое', 'большие', 'крупный', 'крупная', 'крупное'],
    'маленький': ['маленькая', 'маленькое', 'маленькие', 'мелкий', 'мелкая', 'мелкое'],
    'средний': ['средняя', 'среднее', 'средние'],
    
    # Поводы/события (occasion)
    'день рождения': ['др', 'день рождения', 'дню рождения', 'дня рождения', 'именины', 'именинник', 'для именинника', 'на день рождения', 'ко дню рождения'],
    'торжество': ['торжество', 'торжественный', 'на торжество', 'для торжества'],
    'свадьба': ['свадьба', 'свадебный', 'на свадьбу', 'для свадьбы', 'свадебное'],
    'годовщина': ['годовщина', 'годовщину', 'на годовщину', 'для годовщины'],
    'юбилей': ['юбилей', 'юбилейный', 'на юбилей', 'для юбилея'],
    'праздник': ['праздник', 'праздничный', 'на праздник', 'для праздника'],
    'подарок': ['подарок', 'подарочный', 'презент', 'презента', 'для подарка', 'подарочное'],
}

# Словарь для обратного поиска (синоним → основное значение)
SYNONYMS_REVERSE: Dict[str, str] = {}
for main, variants in SYNONYMS_DICT.items():
    for variant in variants:
        SYNONYMS_REVERSE[variant.lower()] = main.lower()

# Глобальный экземпляр MorphAnalyzer для переиспользования (ленивая инициализация)
_pymorphy_analyzer = None

def _get_pymorphy_analyzer():
    """
    Получить глобальный экземпляр MorphAnalyzer (ленивая инициализация)
    
    Returns:
        Экземпляр MorphAnalyzer или None, если pymorphy2 недоступен
    """
    global _pymorphy_analyzer
    if _pymorphy_analyzer is not None:
        return _pymorphy_analyzer
    
    try:
        from pymorphy2 import MorphAnalyzer
        _pymorphy_analyzer = MorphAnalyzer()
        return _pymorphy_analyzer
    except ImportError:
        # pymorphy2 не установлен
        _pymorphy_analyzer = False  # Помечаем как недоступный, чтобы не пытаться снова
        return None
    except Exception as e:
        # Ошибка при инициализации
        _pymorphy_analyzer = False
        return None


def normalize_text_simple(text: str) -> str:
    """Простая нормализация текста
    
    Args:
        text: Текст для нормализации
        
    Returns:
        Нормализованный текст
    """
    if not text:
        return ""
    
    # Замена ё → е
    text = text.replace('ё', 'е').replace('Ё', 'Е')
    
    # Удаление лишних пробелов
    text = ' '.join(text.split())
    
    # Приведение к нижнему регистру
    return text.lower().strip()


def normalize_with_pymorphy(text: str) -> Optional[str]:
    """Нормализация текста с использованием pymorphy2 (с кэшированием экземпляра)
    
    Args:
        text: Текст для нормализации
        
    Returns:
        Нормализованный текст или None, если pymorphy2 недоступен
    """
    # Используем глобальный экземпляр MorphAnalyzer (переиспользование)
    morph = _get_pymorphy_analyzer()
    if morph is None:
        return None
    
    try:
        words = text.split()
        normalized_words = []
        
        for word in words:
            parsed = morph.parse(word)[0]
            normalized_words.append(parsed.normal_form)
        
        return ' '.join(normalized_words)
    except Exception:
        # Ошибка при нормализации - возвращаем простую нормализацию
        return normalize_text_simple(text)


def normalize_text(text: str, use_pymorphy: bool = True) -> str:
    """Нормализация текста (простая + опционально pymorphy2)
    
    Args:
        text: Текст для нормализации
        use_pymorphy: Использовать pymorphy2 если доступен
        
    Returns:
        Нормализованный текст
    """
    # Простая нормализация
    normalized = normalize_text_simple(text)
    
    # Попытка использовать pymorphy2
    if use_pymorphy:
        pymorphy_result = normalize_with_pymorphy(normalized)
        if pymorphy_result:
            return pymorphy_result
    
    return normalized


def find_synonym(word: str, threshold: float = 0.85) -> Optional[str]:
    """Найти синоним для слова
    
    Args:
        word: Слово для поиска синонима
        threshold: Порог схожести для нечеткого сравнения
        
    Returns:
        Основное значение синонима или None
    """
    if not word:
        return None
    
    normalized = normalize_text(word)
    
    # 1. Точный поиск в словаре синонимов
    if normalized in SYNONYMS_REVERSE:
        return SYNONYMS_REVERSE[normalized]
    
    # 2. Нечеткое сравнение с синонимами
    best_match = None
    best_similarity = 0.0
    
    for variant, main in SYNONYMS_REVERSE.items():
        similarity = SequenceMatcher(None, normalized, variant).ratio()
        if similarity > best_similarity and similarity >= threshold:
            best_similarity = similarity
            best_match = main
    
    return best_match


def expand_keywords_with_synonyms(keywords: List[str]) -> Set[str]:
    """Расширить список ключевых слов синонимами
    
    Args:
        keywords: Список ключевых слов
        
    Returns:
        Множество ключевых слов с синонимами
    """
    expanded = set(keywords)
    
    for keyword in keywords:
        normalized = normalize_text(keyword)
        
        # Добавляем все синонимы из словаря
        if normalized in SYNONYMS_REVERSE:
            main = SYNONYMS_REVERSE[normalized]
            if main in SYNONYMS_DICT:
                expanded.update(SYNONYMS_DICT[main])
        
        # Ищем синонимы в словаре
        for main, variants in SYNONYMS_DICT.items():
            if normalized in [v.lower() for v in variants]:
                expanded.update(variants)
    
    return expanded


def fuzzy_match_words(word1: str, word2: str, threshold: float = 0.8) -> bool:
    """Нечеткое сравнение слов
    
    Args:
        word1: Первое слово
        word2: Второе слово
        threshold: Порог схожести (0.0-1.0)
        
    Returns:
        True если слова похожи выше порога
    """
    if not word1 or not word2:
        return False
    
    # Нормализуем оба слова
    norm1 = normalize_text(word1)
    norm2 = normalize_text(word2)
    
    # Точное совпадение после нормализации
    if norm1 == norm2:
        return True
    
    # Нечеткое сравнение
    similarity = SequenceMatcher(None, norm1, norm2).ratio()
    return similarity >= threshold


def check_keywords_fuzzy(text: str, keywords: List[str], threshold: float = 0.8) -> bool:
    """Проверить наличие ключевых слов в тексте с нечетким сравнением
    
    Args:
        text: Текст для проверки
        keywords: Список ключевых слов
        threshold: Порог схожести для нечеткого сравнения
        
    Returns:
        True если найдено совпадение
    """
    normalized_text = normalize_text(text)
    text_words = normalized_text.split()
    
    # Расширяем ключевые слова синонимами
    expanded_keywords = expand_keywords_with_synonyms(keywords)
    
    # Проверяем точное совпадение
    for keyword in expanded_keywords:
        normalized_keyword = normalize_text(keyword)
        if normalized_keyword in normalized_text:
            return True
    
    # Проверяем нечеткое совпадение для каждого слова
    for text_word in text_words:
        for keyword in expanded_keywords:
            if fuzzy_match_words(text_word, keyword, threshold):
                return True
    
    return False

