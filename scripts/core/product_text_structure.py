#!/usr/bin/env python3
"""
Утилита для структурирования текста товара из характеристик
Используется единообразно для векторных эмбеддингов и BM25 поиска

Функции:
- structure_product_text_basic: базовая коллекция (name + category)
- structure_product_text_context: контекстная коллекция (name + category + purpose + style + room)
- structure_product_text: полная коллекция (name + category + material + color + size)
- structure_product_text_extended: промежуточная коллекция (name + category + material + color + size + purpose + style + room)
- structure_product_text_comprehensive: комплексная коллекция (все поля)
"""

from typing import Dict, Any


def structure_product_text_basic(characteristics: Dict[str, Any]) -> str:
    """
    Структурировать текст товара для базовой коллекции (name + category)
    
    Формат:
    Категория: {category}
    Наименование товара: {name}
    
    Args:
        characteristics: Словарь с полями:
            - category (str, optional): Категория товара
            - name (str, optional): Наименование товара
    
    Returns:
        str: Структурированный текст с переносами строк
    """
    parts = []
    
    if characteristics.get('category'):
        parts.append(f"Категория: {characteristics['category']}")
    
    if characteristics.get('name'):
        parts.append(f"\nНаименование товара: {characteristics['name']}")
    
    return "\n".join(parts)


def structure_product_text_context(characteristics: Dict[str, Any]) -> str:
    """
    Структурировать текст товара для контекстной коллекции (name + category + purpose + style + room)
    
    Формат:
    Категория: {category}
    Наименование товара: {name}
    Контекстные характеристики:
    - Назначение: {purpose}
    - Стиль: {style}
    - Помещение: {room}
    
    Args:
        characteristics: Словарь с полями:
            - category (str, optional): Категория товара
            - name (str, optional): Наименование товара
            - purpose (str, optional): Назначение товара
            - style (str, optional): Стиль товара
            - room (str, optional): Помещение
    
    Returns:
        str: Структурированный текст с переносами строк
    """
    parts = []
    
    if characteristics.get('category'):
        parts.append(f"Категория: {characteristics['category']}")
    
    if characteristics.get('name'):
        parts.append(f"\nНаименование товара: {characteristics['name']}")
    
    # Добавляем контекстные характеристики только если они есть
    has_context = False
    context_parts = []
    
    if characteristics.get('purpose'):
        context_parts.append(f"- Назначение: {characteristics['purpose']}")
        has_context = True
    
    if characteristics.get('style'):
        context_parts.append(f"- Стиль: {characteristics['style']}")
        has_context = True
    
    if characteristics.get('room'):
        context_parts.append(f"- Помещение: {characteristics['room']}")
        has_context = True
    
    if has_context:
        parts.append("\nКонтекстные характеристики:")
        parts.extend(context_parts)
    
    return "\n".join(parts)


def structure_product_text(characteristics: Dict[str, Any]) -> str:
    """
    Структурировать текст товара из характеристик для полной коллекции (full_characteristics)
    Единый формат для векторов и BM25
    
    Формат:
    Категория: {category}
    Наименование товара: {name}
    Основные характеристики:
    - Материал: {material}
    - Цвет: {color}
    - Размер: {size}
    
    Args:
        characteristics: Словарь с полями:
            - category (str, optional): Категория товара
            - name (str, optional): Наименование товара
            - material (str, optional): Материал
            - color (str, optional): Цвет
            - size (str, optional): Размер
            - purpose (str, optional): Назначение (не используется в этой функции, см. structure_product_text_context)
            - style (str, optional): Стиль (не используется в этой функции, см. structure_product_text_context)
            - room (str, optional): Помещение (не используется в этой функции, см. structure_product_text_context)
    
    Returns:
        str: Структурированный текст с переносами строк
    """
    parts = []
    
    if characteristics.get('category'):
        parts.append(f"Категория: {characteristics['category']}")
    
    if characteristics.get('name'):
        parts.append(f"\nНаименование товара: {characteristics['name']}")
    
    # Добавляем характеристики только если они есть
    has_characteristics = False
    char_parts = []
    
    if characteristics.get('material'):
        char_parts.append(f"- Материал: {characteristics['material']}")
        has_characteristics = True
    
    if characteristics.get('color'):
        char_parts.append(f"- Цвет: {characteristics['color']}")
        has_characteristics = True
    
    if characteristics.get('size'):
        char_parts.append(f"- Размер: {characteristics['size']}")
        has_characteristics = True
    
    if has_characteristics:
        parts.append("\nОсновные характеристики:")
        parts.extend(char_parts)
    
    return "\n".join(parts)


def structure_product_text_extended(characteristics: Dict[str, Any]) -> str:
    """
    Структурировать текст товара для промежуточной коллекции (extended)
    Включает: category + name + material + color + size + purpose + style + room
    
    Формат:
    Категория: {category}
    Наименование товара: {name}
    Основные характеристики:
    - Материал: {material}
    - Цвет: {color}
    - Размер: {size}
    Контекстные характеристики:
    - Назначение: {purpose}
    - Стиль: {style}
    - Помещение: {room}
    
    Args:
        characteristics: Словарь с полями:
            - category (str, optional): Категория товара
            - name (str, optional): Наименование товара
            - material (str, optional): Материал
            - color (str, optional): Цвет
            - size (str, optional): Размер
            - purpose (str, optional): Назначение товара
            - style (str, optional): Стиль товара
            - room (str, optional): Помещение
    
    Returns:
        str: Структурированный текст с переносами строк
    """
    parts = []
    
    if characteristics.get('category'):
        parts.append(f"Категория: {characteristics['category']}")
    
    if characteristics.get('name'):
        parts.append(f"\nНаименование товара: {characteristics['name']}")
    
    # Основные характеристики (физические)
    has_physical = False
    physical_parts = []
    
    if characteristics.get('material'):
        physical_parts.append(f"- Материал: {characteristics['material']}")
        has_physical = True
    
    if characteristics.get('color'):
        physical_parts.append(f"- Цвет: {characteristics['color']}")
        has_physical = True
    
    if characteristics.get('size'):
        physical_parts.append(f"- Размер: {characteristics['size']}")
        has_physical = True
    
    if has_physical:
        parts.append("\nОсновные характеристики:")
        parts.extend(physical_parts)
    
    # Контекстные характеристики
    has_context = False
    context_parts = []
    
    if characteristics.get('purpose'):
        context_parts.append(f"- Назначение: {characteristics['purpose']}")
        has_context = True
    
    if characteristics.get('style'):
        context_parts.append(f"- Стиль: {characteristics['style']}")
        has_context = True
    
    if characteristics.get('room'):
        context_parts.append(f"- Помещение: {characteristics['room']}")
        has_context = True
    
    if has_context:
        parts.append("\nКонтекстные характеристики:")
        parts.extend(context_parts)
    
    return "\n".join(parts)


def structure_product_text_comprehensive(characteristics: Dict[str, Any]) -> str:
    """
    Структурировать текст товара для комплексной коллекции (comprehensive)
    Включает все извлекаемые поля: category, name, material, color, size, purpose, style, room,
    occasion, design_details, features, collection, quantity
    
    Формат:
    Категория: {category}
    Наименование товара: {name}
    Основные характеристики:
    - Материал: {material}
    - Цвет: {color}
    - Размер: {size}
    Контекстные характеристики:
    - Назначение: {purpose}
    - Стиль: {style}
    - Помещение: {room}
    Повод/событие: {occasion}
    Детали дизайна: {design_details}
    Особые свойства: {features}
    Коллекция: {collection}
    Комплектность: {quantity}
    
    Args:
        characteristics: Словарь с полями:
            - category (str, optional): Категория товара
            - name (str, optional): Наименование товара
            - material (str, optional): Материал
            - color (str, optional): Цвет
            - size (str, optional): Размер
            - purpose (str, optional): Назначение товара
            - style (str, optional): Стиль товара
            - room (str, optional): Помещение
            - occasion (str, optional): Повод/событие
            - design_details (str, optional): Детали дизайна
            - features (str, optional): Особые свойства
            - collection (str, optional): Коллекция
            - quantity (str, optional): Комплектность
    
    Returns:
        str: Структурированный текст с переносами строк
    """
    parts = []
    
    if characteristics.get('category'):
        parts.append(f"Категория: {characteristics['category']}")
    
    if characteristics.get('name'):
        parts.append(f"\nНаименование товара: {characteristics['name']}")
    
    # Основные характеристики (физические)
    has_physical = False
    physical_parts = []
    
    if characteristics.get('material'):
        physical_parts.append(f"- Материал: {characteristics['material']}")
        has_physical = True
    
    if characteristics.get('color'):
        physical_parts.append(f"- Цвет: {characteristics['color']}")
        has_physical = True
    
    if characteristics.get('size'):
        physical_parts.append(f"- Размер: {characteristics['size']}")
        has_physical = True
    
    if has_physical:
        parts.append("\nОсновные характеристики:")
        parts.extend(physical_parts)
    
    # Контекстные характеристики
    has_context = False
    context_parts = []
    
    if characteristics.get('purpose'):
        context_parts.append(f"- Назначение: {characteristics['purpose']}")
        has_context = True
    
    if characteristics.get('style'):
        context_parts.append(f"- Стиль: {characteristics['style']}")
        has_context = True
    
    if characteristics.get('room'):
        context_parts.append(f"- Помещение: {characteristics['room']}")
        has_context = True
    
    if has_context:
        parts.append("\nКонтекстные характеристики:")
        parts.extend(context_parts)
    
    # Дополнительные характеристики
    additional_parts = []
    
    if characteristics.get('occasion'):
        additional_parts.append(f"Повод/событие: {characteristics['occasion']}")
    
    if characteristics.get('design_details'):
        additional_parts.append(f"Детали дизайна: {characteristics['design_details']}")
    
    if characteristics.get('features'):
        additional_parts.append(f"Особые свойства: {characteristics['features']}")
    
    if characteristics.get('collection'):
        additional_parts.append(f"Коллекция: {characteristics['collection']}")
    
    if characteristics.get('quantity'):
        additional_parts.append(f"Комплектность: {characteristics['quantity']}")
    
    if additional_parts:
        parts.append("\n" + "\n".join(additional_parts))
    
    return "\n".join(parts)

