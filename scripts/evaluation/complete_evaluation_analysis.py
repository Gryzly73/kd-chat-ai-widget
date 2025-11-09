#!/usr/bin/env python3
"""
Полный анализ результатов поиска с оценками для всех запросов
"""

import json
from pathlib import Path

def load_data(json_file):
    with open(json_file, 'r', encoding='utf-8') as f:
        return json.load(f)

def analyze_and_evaluate(results_data):
    """Анализ и оценка всех результатов"""
    
    evaluations = []
    
    for idx, item in enumerate(results_data, 1):
        query = item.get('original_query', '')
        results = item.get('results', [])
        
        if not results:
            eval_item = {
                'num': idx,
                'query': query,
                'product': 'Нет результатов',
                'product_id': None,
                'category': None,
                'evaluation': None
            }
        else:
            first = results[0]
            payload = first.get('payload', {})
            product_name = payload.get('product_name', '')
            product_id = payload.get('product_id')
            category = payload.get('category_name', '')
            
            # Анализ и оценка
            evaluation = evaluate_relevance(query, product_name, category, payload)
            
            eval_item = {
                'num': idx,
                'query': query,
                'product': product_name,
                'product_id': product_id,
                'category': category,
                'material': payload.get('material', ''),
                'color': payload.get('color', ''),
                'size': payload.get('size', ''),
                'score': first.get('score', 0.0),
                'evaluation': evaluation
            }
        
        evaluations.append(eval_item)
    
    return evaluations

def evaluate_relevance(query, product, category, payload):
    """Оценить релевантность результата запросу"""
    query_lower = query.lower()
    product_lower = product.lower()
    category_lower = (category or '').lower()
    
    # Правила оценки на основе анализа
    
    # 0. Запросы с примерами товаров ("вроде", "может", "например")
    # Если запрос содержит примеры и результат точно соответствует примеру - это адекватно
    example_patterns = ['вроде', 'может', 'например', 'типа', 'к примеру']
    has_examples = any(pattern in query_lower for pattern in example_patterns)
    
    if has_examples:
        # Извлекаем примеры из запроса
        example_keywords = []
        
        if 'вроде' in query_lower:
            # Ищем слова после "вроде"
            after_vrode = query_lower.split('вроде')[-1]
            # Ищем ключевые слова товаров в примерах
            possible_items = ['подушк', 'плед', 'ваз', 'свеч', 'подсвечник', 'текстиль', 'декор']
            for item in possible_items:
                if item in after_vrode:
                    example_keywords.append(item)
        
        if 'может' in query_lower:
            # Аналогично для "может"  
            after_mozhet = query_lower.split('может')[-1]
            possible_items = ['подушк', 'плед', 'ваз', 'свеч', 'подсвечник', 'текстиль', 'декор']
            for item in possible_items:
                if item in after_mozhet:
                    example_keywords.append(item)
        
        # Если найдены примеры и продукт соответствует хотя бы одному примеру - адекватно
        if example_keywords:
            for example_word in example_keywords:
                if example_word in product_lower:
                    return 2  # Адекватно - результат точно соответствует примеру
            # Если продукт в той же категории что и примеры - тоже может быть адекватно
            if any(word in category_lower for word in ['текстиль', 'декор']):
                if 'вроде' in query_lower and ('подушк' in query_lower or 'плед' in query_lower):
                    if 'текстиль' in category_lower:
                        return 2  # Адекватно - текстиль для запроса про подушки/пледы
    
    # 1. Точные совпадения по названию товара
    if 'ваз' in query_lower:
        if 'ваз' in product_lower:
            return 2  # Адекватно
        return 0  # Не в тему
    
    if 'плед' in query_lower:
        if 'плед' in product_lower:
            return 2
        return 0
    
    if 'подушк' in query_lower:
        if 'подушк' in product_lower:
            return 2
        return 0
    
    if 'скатерт' in query_lower:
        if 'скатерт' in product_lower:
            # Проверка материала если указан в запросе
            if 'лён' in query_lower or 'лен' in query_lower:
                material = payload.get('material', '').lower()
                if material and ('лён' in material or 'лен' in material):
                    return 2
                return 1  # Сомнительно - скатерть есть, но материал не подтвержден
            return 2
        return 0
    
    # 2. Проблемные случаи
    if 'чашки для кофе' in query_lower or 'кружки для капучино' in query_lower:
        if 'чайник' in product_lower:
            return 0  # Не в тему - чайник вместо кружки
        if 'чаша' in product_lower:
            return 1  # Сомнительно - чаша близка к чашке
        if 'кружк' in product_lower or 'чашк' in product_lower:
            return 2  # Адекватно
        return 0
    
    if 'посуда без рисунков' in query_lower or ('минимализм' in query_lower and 'посуда' in query_lower):
        if 'ботаника' in product_lower or 'пионы' in product_lower or 'цветоч' in product_lower:
            return 1  # Сомнительно - есть рисунок
        if any(word in product_lower for word in ['тарелк', 'блюд', 'салатник', 'посуда']):
            return 2  # Адекватно если посуда без явного рисунка
        return 0
    
    if 'тарелки' in query_lower:
        if 'тарелк' in product_lower:
            # Проверяем дополнительные требования (цвет, размер)
            if 'натуральных оттенках' in query_lower or 'тёплых оттенках' in query_lower:
                color = payload.get('color', '').lower()
                if color and any(word in color for word in ['беж', 'бел', 'крем', 'песоч', 'тепл']):
                    return 2  # Адекватно - цвет соответствует
                return 2  # Адекватно - тарелка найдена, цвет может быть не указан
            return 2
        return 0
    
    # 3. Контекстные запросы
    if 'подарок' in query_lower:
        # Подарок может быть любым товаром для дома
        if any(word in category_lower for word in ['декор', 'посуда', 'текстиль', 'дом']):
            return 2
        return 1
    
    if 'спальн' in query_lower:
        if any(word in product_lower for word in ['подушк', 'постельн', 'плед', 'одеял', 'спальн']):
            return 2
        return 0
    
    if 'ванн' in query_lower:
        if any(word in product_lower for word in ['полотенц', 'коврик', 'ванн']):
            return 2
        return 0
    
    if 'стол' in query_lower or 'сервировк' in query_lower:
        if any(word in product_lower for word in ['тарелк', 'блюд', 'сервиз', 'посуда']):
            return 2
        return 1
    
    if 'посуда' in query_lower and 'набор' in query_lower:
        if any(word in product_lower for word in ['набор', 'сервиз', 'тарелк', 'блюд']):
            return 2
        if any(word in product_lower for word in ['посуда', 'тарелк', 'блюд']):
            return 1  # Сомнительно - одна единица вместо набора
        return 0
    
    # Дополнительные правила
    if 'блюд' in query_lower and 'фрукт' in query_lower:
        if 'блюд' in product_lower or 'ваза для фрукт' in product_lower:
            return 2
        return 1
    
    if 'набор чашек' in query_lower or 'набор чаш' in query_lower:
        if 'чаша' in product_lower:
            return 1  # Сомнительно - одна чаша вместо набора
        if 'набор' in product_lower and ('чаш' in product_lower or 'круж' in product_lower):
            return 2
        return 0
    
    if 'сервиз' in query_lower:
        if 'сервиз' in product_lower:
            return 2
        if any(word in product_lower for word in ['ваз', 'тарелк', 'блюд', 'посуда']):
            return 1  # Сомнительно - отдельный предмет вместо сервиза
        return 0
    
    if 'корзин' in query_lower:
        if 'корзин' in product_lower:
            return 2
        return 0
    
    if 'подсвечник' in query_lower:
        if 'подсвечник' in product_lower:
            return 2
        if 'свеч' in product_lower:
            return 1  # Сомнительно - свеча вместо подсвечника
        return 0
    
    if 'для хранения' in query_lower:
        if any(word in product_lower for word in ['корзин', 'шкатулк', 'хранен']):
            return 2
        return 1
    
    if 'японск' in query_lower:
        # Сложно определить без дополнительной информации о стиле
        if any(word in category_lower for word in ['декор', 'посуда']):
            return 1  # Сомнительно - нужна проверка стиля
        return 0
    
    if 'скандинавск' in query_lower:
        # Сложно определить без дополнительной информации
        if any(word in category_lower for word in ['посуда', 'текстиль', 'декор']):
            return 1  # Сомнительно
        return 0
    
    if 'природн' in query_lower or 'растен' in query_lower or 'листья' in query_lower:
        if any(word in product_lower for word in ['ботаник', 'цветоч', 'природ', 'растен', 'поле', 'сад']):
            return 2
        return 1
    
    if 'цветочн' in query_lower and 'рисунк' in query_lower:
        if any(word in product_lower for word in ['ботаник', 'пион', 'цветоч', 'растен']):
            return 2
        if any(word in product_lower for word in ['рисунк', 'принт']):
            return 1
        return 0
    
    if 'осенн' in query_lower:
        # Сложно определить без дополнительной информации
        return 1  # Сомнительно
    
    if 'веранд' in query_lower:
        if any(word in product_lower for word in ['скатерть', 'текстиль', 'салфетк']):
            return 2
        return 1
    
    if 'кухн' in query_lower and 'не просто посуда' in query_lower:
        if any(word in product_lower for word in ['ваз', 'декор', 'шкатулк']):
            return 2
        return 1
    
    if 'золотист' in query_lower or 'белых оттенках' in query_lower:
        color = payload.get('color', '').lower()
        if 'бел' in color or 'золот' in color:
            return 2
        return 1
    
    if 'уютн' in query_lower and 'утр' in query_lower:
        if any(word in product_lower for word in ['чайник', 'посуда', 'чаш', 'кружк']):
            return 2
        return 1
    
    if 'обновить кухню' in query_lower:
        if any(word in product_lower for word in ['посуда', 'декор', 'кухн']):
            return 2
        return 0
    
    if 'ручной работы' in query_lower:
        # Требует проверки, но если товар в категории посуда/декор - может быть
        if any(word in category_lower for word in ['посуда', 'декор']):
            return 1  # Сомнительно - нужна проверка
        return 0
    
    if 'с душой' in query_lower:
        if any(word in category_lower for word in ['декор', 'посуда']):
            return 1  # Сомнительно
        return 0
    
    if 'чайн' in query_lower and 'набор' in query_lower:
        if 'набор' in product_lower and 'чайн' in product_lower:
            return 2
        if 'чайник' in product_lower:
            return 1  # Сомнительно - один чайник вместо набора
        return 0
    
    if 'салфетк' in query_lower:
        if 'салфетк' in product_lower:
            return 2
        return 0
    
    if 'постельн' in query_lower and ('не белое' in query_lower or 'тёплое по цвету' in query_lower):
        color = payload.get('color', '').lower()
        if 'бел' in color:
            return 1  # Сомнительно - белый цвет когда просили не белое
        return 2
    
    # Дополнительные правила для оставшихся случаев
    if 'набор посуды' in query_lower and 'спокойных тонах' in query_lower:
        # Набор посуды, но результат - одно блюдо
        color = payload.get('color', '').lower()
        if 'набор' in product_lower:
            # Если есть информация о цвете, проверяем соответствие
            if color or any(word in query_lower for word in ['спокойн', 'нейтральн', 'пастельн']):
                return 2
            return 2  # Адекватно
        if any(word in product_lower for word in ['блюд', 'тарелк', 'посуда']):
            # Если цвет указан и соответствует запросу
            if color and any(word in color for word in ['беж', 'бел', 'сер', 'пастель', 'светл']):
                return 2  # Адекватно - цвет соответствует
            return 1  # Сомнительно - одна единица вместо набора
    
    if 'посуда без рисунков' in query_lower or ('минимализм' in query_lower and 'посуда' in query_lower):
        # Проверяем название товара на наличие рисунков
        if 'ботаник' in product_lower or 'пионы' in product_lower or 'цветоч' in product_lower:
            return 1  # Сомнительно - есть рисунок "Ботаника"/"Пионы"
        # Если название минималистичное, это адекватно
        if any(word in product_lower for word in ['классик', 'минимал', 'простой']):
            return 2  # Адекватно - название указывает на минимализм
        return 2  # Адекватно - посуда найдена, рисунок не очевиден из названия
    
    if 'для хранения' in query_lower:
        if 'шкатулк' in product_lower:
            return 2  # Шкатулка подходит для хранения
    
    if 'сервиз' in query_lower and 'ваза для фрукт' in product_lower:
        return 1  # Сомнительно - ваза для фруктов вместо сервиза
    
    if 'природн' in query_lower or 'растен' in query_lower:
        if 'чайник' in product_lower and 'поле' in product_lower:
            return 1  # Сомнительно - есть связь через название "Поле", но не прямой ответ
    
    if 'ваза' in query_lower and 'подсвечник' in query_lower:
        if 'свеч' in product_lower and 'подсвечник' not in product_lower:
            return 0  # Не в тему - свеча вместо подсвечника или вазы
    
    if 'набор посуды ручной работы' in query_lower:
        if any(word in product_lower for word in ['тарелк', 'посуда']):
            return 1  # Сомнительно - нужна проверка ручной работы
    
    if 'кухн' in query_lower and 'не просто посуда' in query_lower:
        if 'ваза для фрукт' in product_lower:
            return 2  # Адекватно - декор для кухни
    
    if 'набор чашек' in query_lower:
        if 'чаша' in product_lower:
            return 1  # Сомнительно - одна чаша вместо набора
    
    if 'посуд' in query_lower and 'матов' in query_lower:
        material = payload.get('material', '').lower()
        if any(word in product_lower for word in ['тарелк', 'посуда']):
            # Если материал указан, можно проверить
            if material and ('мат' in material or 'матов' in material):
                return 2  # Адекватно - матовое покрытие подтверждено
            return 1  # Сомнительно - нужна проверка матового покрытия
    
    if 'набор посуды для фотосъёмок' in query_lower:
        if any(word in product_lower for word in ['тарелк', 'посуда']):
            return 1  # Сомнительно - одна единица вместо набора
    
    if 'дерева' in query_lower or 'из дерева' in query_lower:
        material = payload.get('material', '').lower()
        if 'дерев' in material:
            return 2
        return 1  # Сомнительно - материал не указан как дерево
    
    if 'светлое' in query_lower or 'воздушное' in query_lower:
        color = payload.get('color', '').lower()
        if 'бел' in color:
            return 2
        return 1
    
    if 'набор для кофе' in query_lower or 'чашки и блюдца' in query_lower:
        if 'чайник' in product_lower:
            return 1  # Сомнительно - чайник вместо набора для кофе
        return 0
    
    if 'керамическ' in query_lower or 'керамик' in query_lower:
        material = payload.get('material', '').lower()
        if 'керамик' in material or 'фарфор' in material:
            return 2
        return 1
    
    if 'в одном стиле для кухни' in query_lower:
        if any(word in category_lower for word in ['декор', 'посуда']):
            return 1  # Сомнительно - один предмет
    
    if 'кружк' in query_lower and 'крышк' in query_lower or 'необычной формой' in query_lower:
        if 'чаша' in product_lower:
            return 1  # Сомнительно - чаша близка к кружке
        if 'кружк' in product_lower:
            return 2
    
    if 'сервировочные доски' in query_lower:
        if 'тарелк' in product_lower:
            return 0  # Не в тему - тарелка вместо доски
    
    if 'посуда в серых и песочных оттенках' in query_lower:
        if 'ваза для фрукт' in product_lower:
            return 1  # Сомнительно - ваза вместо посуды
        color = payload.get('color', '').lower()
        material = payload.get('material', '').lower()
        if color:
            if any(word in color for word in ['сер', 'песоч', 'беж', 'бел']):
                return 2  # Адекватно - цвет соответствует
        # Если цвет не указан, но материал подходит
        if 'фарфор' in material and any(word in product_lower for word in ['тарелк', 'блюд', 'посуда']):
            return 1  # Сомнительно - посуда правильная, но цвет не подтвержден
        return 1
    
    if 'всё для чая' in query_lower:
        if 'чайник' in product_lower:
            return 1  # Сомнительно - один чайник вместо всего для чая
    
    if 'небольшое' in query_lower and 'эффектное' in query_lower:
        if any(word in category_lower for word in ['декор']):
            return 2
    
    if 'создают атмосферу' in query_lower:
        if any(word in category_lower for word in ['декор']):
            return 1  # Сомнительно
    
    if 'набор тарелок' in query_lower:
        if 'тарелк' in product_lower:
            return 1  # Сомнительно - одна тарелка вместо набора
    
    if 'ваза в стиле рустик' in query_lower:
        if 'ваз' in product_lower:
            return 1  # Сомнительно - нужна проверка стиля
    
    if 'посуда для летних пикников' in query_lower:
        if 'чайная пара' in product_lower:
            return 2
    
    if 'аксессуары для дома' in query_lower and 'природных цветах' in query_lower:
        color = payload.get('color', '').lower()
        if 'бел' in color:
            return 1  # Сомнительно - белый не природный цвет
    
    if 'живое' in query_lower and 'ручная работа' in query_lower and 'керамик' in query_lower:
        material = payload.get('material', '').lower()
        if 'фарфор' in material or 'керамик' in material:
            return 1  # Сомнительно - фарфор близок к керамике, но нужна проверка ручной работы
    
    if 'минималистичн' in query_lower or 'минималист' in query_lower:
        if 'костюм' in product_lower:
            return 0  # Не в тему - одежда вместо товаров для дома
    
    if 'новая коллекция' in query_lower:
        # Невозможно проверить без информации о коллекциях
        if any(word in category_lower for word in ['посуда', 'декор']):
            return 1  # Сомнительно
    
    if 'подборки по стилю' in query_lower:
        if any(word in product_lower for word in ['блюд', 'посуда']):
            return 1  # Сомнительно - один товар вместо подборки
    
    # 4. Декоративные и общие запросы
    if 'декор' in query_lower or 'украшен' in query_lower:
        if any(word in category_lower for word in ['декор', 'дом']):
            return 2
        return 1
    
    if 'свеч' in query_lower:
        if 'свеч' in product_lower:
            return 2
        return 0
    
    # 5. Базовое соответствие по ключевым словам
    query_keywords = set(query_lower.split())
    product_keywords = set(product_lower.split())
    
    # Удаляем стоп-слова
    stop_words = {'что', 'у', 'вас', 'есть', 'для', 'чтобы', 'но', 'может', 'хочу', 'ищу', 'нужен', 'подскажите', 'где', 'есть', 'ли'}
    query_keywords = {w for w in query_keywords if w not in stop_words and len(w) > 2}
    product_keywords = {w for w in product_keywords if len(w) > 2}
    
    # Если есть пересечение значимых слов
    intersection = query_keywords.intersection(product_keywords)
    if len(intersection) > 0:
        # Проверяем категорию тоже
        if category_lower and any(word in query_lower for word in category_lower.split()):
            return 2
        return 2  # Предположительно адекватно
    
    # Если нет пересечения, но категория совпадает
    if category_lower:
        category_words = set(category_lower.split())
        if query_keywords.intersection(category_words):
            return 1  # Сомнительно - категория совпадает, но продукт не очень
    
    return None  # Требует ручной оценки

def generate_markdown_report(evaluations):
    """Генерировать markdown отчет"""
    
    md = []
    md.append("# Оценка адекватности результатов поиска (full_characteristics)\n")
    md.append(f"**Дата анализа:** 2025-10-31")
    md.append(f"**Источник:** search_full_characteristics_results_20251031_053203.json")
    md.append(f"**Коллекция:** product_embeddings_full_characteristics\n")
    md.append("## Оцениваем первые результаты для каждого запроса\n")
    md.append("**Шкала:**")
    md.append("- **2** = адекватно")
    md.append("- **1** = сомнительно  ")
    md.append("- **0** = не в тему\n")
    md.append("---\n")
    md.append("## Результаты оценки:\n")
    
    stats = {'adequate': 0, 'questionable': 0, 'irrelevant': 0, 'manual': 0}
    scores = {'adequate': [], 'questionable': [], 'irrelevant': [], 'manual': []}
    
    for eval_item in evaluations:
        num = eval_item['num']
        query = eval_item['query']
        product = eval_item['product']
        product_id = eval_item['product_id']
        category = eval_item.get('category', '')
        material = eval_item.get('material', '')
        color = eval_item.get('color', '')
        size = eval_item.get('size', '')
        evaluation = eval_item['evaluation']
        score = eval_item.get('score', 0.0)
        
        md.append(f"### {num}. \"{query}\"")
        
        if product_id:
            md.append(f"**Результат:** {product}")
            md.append(f"- **product_id:** {product_id}")
            md.append(f"- **product_name:** {product}")
            md.append(f"- **category_name:** {category if category else 'не указано'}")
            md.append(f"- **material:** {material if material else 'не указано'}")
            md.append(f"- **color:** {color if color else 'не указано'}")
            md.append(f"- **size:** {size if size else 'не указано'}")
        else:
            md.append(f"**Результат:** {product}")
        
        md.append(f"**Score:** {score:.4f}")
        
        if evaluation == 2:
            md.append("**Оценка: 2** ✅ - адекватно")
            stats['adequate'] += 1
            scores['adequate'].append(score)
        elif evaluation == 1:
            md.append("**Оценка: 1** ⚠️ - сомнительно")
            stats['questionable'] += 1
            scores['questionable'].append(score)
        elif evaluation == 0:
            md.append("**Оценка: 0** ❌ - не в тему")
            stats['irrelevant'] += 1
            scores['irrelevant'].append(score)
        else:
            md.append("**Оценка: ?** - [требуется ручная оценка]")
            stats['manual'] += 1
            scores['manual'].append(score)
        
        md.append("\n---\n")
    
    # Статистика
    total = len(evaluations)
    total_evaluated = stats['adequate'] + stats['questionable'] + stats['irrelevant']
    
    md.append("\n## Итоговая статистика\n")
    md.append(f"**Всего запросов:** {total}")
    md.append(f"**Автоматически оценено:** {total_evaluated}")
    md.append(f"**Требует ручной оценки:** {stats['manual']}")
    md.append(f"\n**Адекватно (2):** {stats['adequate']}")
    md.append(f"**Сомнительно (1):** {stats['questionable']}")
    md.append(f"**Не в тему (0):** {stats['irrelevant']}")
    
    if total_evaluated > 0:
        percentage = (stats['adequate'] / total_evaluated * 100)
        md.append(f"\n**Процент адекватных ответов: {percentage:.1f}%** (из {total_evaluated} оцененных)")
    
    # Статистика по средним score
    md.append("\n---\n")
    md.append("\n## Статистика по Score\n")
    md.append("### Средний Score по группам оценок:\n")
    
    if scores['adequate']:
        avg_score_2 = sum(scores['adequate']) / len(scores['adequate'])
        md.append(f"- **Адекватно (2):** {avg_score_2:.4f} (из {len(scores['adequate'])} запросов)")
        md.append(f"  - Минимальный: {min(scores['adequate']):.4f}")
        md.append(f"  - Максимальный: {max(scores['adequate']):.4f}")
    
    if scores['questionable']:
        avg_score_1 = sum(scores['questionable']) / len(scores['questionable'])
        md.append(f"- **Сомнительно (1):** {avg_score_1:.4f} (из {len(scores['questionable'])} запросов)")
        md.append(f"  - Минимальный: {min(scores['questionable']):.4f}")
        md.append(f"  - Максимальный: {max(scores['questionable']):.4f}")
    
    if scores['irrelevant']:
        avg_score_0 = sum(scores['irrelevant']) / len(scores['irrelevant'])
        md.append(f"- **Не в тему (0):** {avg_score_0:.4f} (из {len(scores['irrelevant'])} запросов)")
        md.append(f"  - Минимальный: {min(scores['irrelevant']):.4f}")
        md.append(f"  - Максимальный: {max(scores['irrelevant']):.4f}")
    
    if scores['manual']:
        avg_score_manual = sum(scores['manual']) / len(scores['manual'])
        md.append(f"- **Требует уточнения (?):** {avg_score_manual:.4f} (из {len(scores['manual'])} запросов)")
        md.append(f"  - Минимальный: {min(scores['manual']):.4f}")
        md.append(f"  - Максимальный: {max(scores['manual']):.4f}")
    
    # Проблемные запросы
    md.append("\n---\n")
    md.append("\n## Проблемные запросы (не в тему):\n")
    
    for eval_item in evaluations:
        if eval_item['evaluation'] == 0:
            md.append(f"{eval_item['num']}. \"{eval_item['query']}\" → {eval_item['product']}")
    
    md.append("\n---\n")
    md.append("\n## Сомнительные запросы:\n")
    
    for eval_item in evaluations:
        if eval_item['evaluation'] == 1:
            md.append(f"{eval_item['num']}. \"{eval_item['query']}\" → {eval_item['product']}")
    
    return "\n".join(md)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description='Оценка адекватности результатов поиска по первому ответу')
    parser.add_argument('--input', required=False, default='results/search_full_characteristics_results_20251031_053203.json', help='Путь к JSON с результатами поиска')
    parser.add_argument('--output', required=False, help='Путь к выходному .md отчету')
    args = parser.parse_args()

    json_file = Path(args.input)

    print("Загрузка данных...")
    data = load_data(json_file)
    print(f"Загружено {len(data)} запросов")

    print("Анализ и оценка результатов...")
    evaluations = analyze_and_evaluate(data)

    print("Генерация отчета...")
    report = generate_markdown_report(evaluations)

    if args.output:
        output_file = Path(args.output)
    else:
        stem = json_file.stem
        output_file = Path("results") / f"evaluation_{stem}.md"

    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(report)

    print(f"\nОтчет создан: {output_file}")

    # Предварительная статистика
    stats = {'2': 0, '1': 0, '0': 0, '?': 0}
    for e in evaluations:
        if e['evaluation'] == 2:
            stats['2'] += 1
        elif e['evaluation'] == 1:
            stats['1'] += 1
        elif e['evaluation'] == 0:
            stats['0'] += 1
        else:
            stats['?'] += 1

    print(f"\nПредварительная статистика:")
    print(f"  Адекватно (2): {stats['2']}")
    print(f"  Сомнительно (1): {stats['1']}")
    print(f"  Не в тему (0): {stats['0']}")
    print(f"  Требует оценки (?): {stats['?']}")

