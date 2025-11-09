#!/usr/bin/env python3
"""
Анализ качества извлечения характеристик из читаемого отчета

Оценивает адекватность и полноту формирования структуры полей:
- 2: адекватное заполнение
- 1: сомнительно
- 0: нужные поля не заполнены или заполнены очевидно неверно

Использование:
  python -m scripts.yandexgpt.analyze_extraction_quality \
    results/extracted_characteristics_20251106_114409_readable_report.md \
    --limit 40 \
    --output results/extraction_quality_analysis.json
"""

import re
import json
import argparse
from pathlib import Path
from typing import Dict, List, Any, Tuple
from datetime import datetime


class ExtractionQualityAnalyzer:
    """Анализатор качества извлечения характеристик"""
    
    def __init__(self):
        self.products = []
        self.analysis_results = []
    
    def parse_report_file(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Парсить Markdown отчет и извлечь информацию о товарах
        
        Returns:
            Список словарей с информацией о товарах
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Разделяем на секции по товарам
        product_sections = re.split(r'={100}\nТОВАР #(\d+):', content)
        
        products = []
        
        # Пропускаем первый элемент (заголовок отчета)
        for i in range(1, len(product_sections), 2):
            if i + 1 >= len(product_sections):
                break
            
            product_id = product_sections[i].strip()
            product_content = product_sections[i + 1]
            
            # Извлекаем название товара
            name_match = re.search(r'^(.+?)\n={100}', product_content, re.MULTILINE)
            product_name = name_match.group(1).strip() if name_match else "Без названия"
            
            # Извлекаем исходные данные
            original_section = re.search(r'ИСХОДНЫЕ ДАННЫЕ:\n-{100}\n(.*?)\n\nИЗВЛЕЧЕННЫЕ ХАРАКТЕРИСТИКИ:', 
                                        product_content, re.DOTALL)
            original_data = {}
            if original_section:
                original_text = original_section.group(1)
                
                name_match = re.search(r'Name:\s+(.+?)(?:\nShort:|$)', original_text, re.MULTILINE)
                original_data['name'] = name_match.group(1).strip() if name_match else ""
                
                short_match = re.search(r'Short:\s+(.+?)(?:\nText:|Category:|$)', original_text, re.DOTALL)
                if short_match:
                    short_text = short_match.group(1)
                    # Убираем переносы строк с отступом
                    short_text = re.sub(r'\n\s{20}', ' ', short_text)
                    original_data['short'] = short_text.strip()
                else:
                    original_data['short'] = ""
                
                text_match = re.search(r'Text:\s+(.+?)(?:\nCategory:|$)', original_text, re.DOTALL)
                if text_match:
                    text_content = text_match.group(1)
                    # Убираем переносы строк с отступом
                    text_content = re.sub(r'\n\s{20}', ' ', text_content)
                    original_data['text'] = text_content.strip()
                else:
                    original_data['text'] = ""
                
                category_match = re.search(r'Category:\s+(.+?)(?:\n|$)', original_text, re.MULTILINE)
                original_data['category'] = category_match.group(1).strip() if category_match else ""
            
            # Извлекаем извлеченные характеристики
            extracted_section = re.search(r'ИЗВЛЕЧЕННЫЕ ХАРАКТЕРИСТИКИ:\n-{100}\n(.*?)\n\nМЕТАДАННЫЕ:', 
                                         product_content, re.DOTALL)
            extracted_data = {}
            if extracted_section:
                extracted_text = extracted_section.group(1)
                
                fields = [
                    'name', 'category', 'material', 'color', 'size', 
                    'purpose', 'style', 'room', 'occasion', 'design_details', 
                    'features', 'collection', 'quantity'
                ]
                
                # Маппинг названий полей в отчете
                field_mapping = {
                    'name': r'Name\.+',
                    'category': r'Category\.+',
                    'material': r'Material\.+',
                    'color': r'Color\.+',
                    'size': r'Size\.+',
                    'purpose': r'Purpose\.+',
                    'style': r'Style\.+',
                    'room': r'Room\.+',
                    'occasion': r'Occasion\.+',
                    'design_details': r'Design Details\.+',
                    'features': r'Features\.+',
                    'collection': r'Collection\.+',
                    'quantity': r'Quantity\.+'
                }
                
                for field in fields:
                    pattern = field_mapping.get(field, rf'{field.capitalize()}\.+')
                    # Ищем поле в формате "Field Name........ value"
                    match = re.search(pattern + r'\s+(.+?)(?:\n(?:[A-Z]|МЕТАДАННЫЕ)|$)', extracted_text, re.MULTILINE | re.IGNORECASE | re.DOTALL)
                    if match:
                        value = match.group(1).strip()
                        # Убираем "(пусто)" и переносы строк
                        if value == "(пусто)":
                            value = ""
                        else:
                            # Убираем переносы строк с отступом
                            value = re.sub(r'\n\s{20}', ' ', value).strip()
                        extracted_data[field] = value
                    else:
                        extracted_data[field] = ""
            
            # Вычисляем длину исходного текста
            original_text_length = len(original_data.get('short', '')) + len(original_data.get('text', ''))
            
            products.append({
                'product_id': product_id,
                'product_name': product_name,
                'original_data': original_data,
                'extracted_data': extracted_data,
                'original_text_length': original_text_length
            })
        
        return products
    
    def evaluate_field(self, field_name: str, extracted_value: str, original_data: Dict[str, Any]) -> Tuple[int, str]:
        """
        Оценить качество заполнения поля
        
        Returns:
            (score, reason): кортеж из оценки (2/1/0) и причины
        """
        if not extracted_value or extracted_value.strip() == "":
            # Поле не заполнено - проверяем, должно ли оно быть заполнено
            original_text = (original_data.get('short', '') + ' ' + original_data.get('text', '')).lower()
            
            # Критические поля, которые должны быть заполнены если есть информация
            critical_fields = {
                'name': ['название', 'товар', 'изделие', 'предмет'],
                'category': ['категория', 'тип', 'вид'],
                'material': ['материал', 'состав', 'изготовлен', 'хлопок', 'лен', 'керамика', 'стекло', 'дерево'],
                'color': ['цвет', 'окраска', 'оттенок', 'красный', 'синий', 'белый', 'черный'],
                'size': ['размер', 'размеры', 's', 'm', 'l', 'xl', 'см', 'мм', 'мл', 'литр']
            }
            
            if field_name in critical_fields:
                keywords = critical_fields[field_name]
                if any(keyword in original_text for keyword in keywords):
                    return (0, f"Поле не заполнено, хотя в исходном тексте есть информация о {field_name}")
                else:
                    return (1, "Поле не заполнено, возможно информации не было в исходном тексте")
            
            # Некритические поля
            return (1, "Поле не заполнено, возможно информации не было в исходном тексте")
        
        # Поле заполнено - проверяем адекватность
        extracted_lower = extracted_value.lower()
        original_text = (original_data.get('short', '') + ' ' + original_data.get('text', '')).lower()
        
        # Проверка на очевидно неверные значения
        invalid_patterns = {
            'name': ['не указано', 'н/д', 'н/а', 'неизвестно'],
            'category': ['не указано', 'н/д', 'н/а', 'неизвестно', 'другое'],
            'material': ['не указано', 'н/д', 'н/а', 'неизвестно', 'материал не указан'],
            'color': ['не указано', 'н/д', 'н/а', 'неизвестно', 'цвет не указан'],
        }
        
        if field_name in invalid_patterns:
            for pattern in invalid_patterns[field_name]:
                if pattern in extracted_lower:
                    return (0, f"Извлечено неверное значение: '{extracted_value}' (содержит '{pattern}')")
        
        # Проверка на соответствие исходному тексту
        if field_name in ['material', 'color', 'size', 'purpose', 'style', 'room']:
            # Для этих полей проверяем, есть ли упоминание в исходном тексте
            field_keywords = {
                'material': ['материал', 'состав', 'изготовлен', 'хлопок', 'лен', 'керамика', 'стекло', 'дерево', 'металл'],
                'color': ['цвет', 'окраска', 'оттенок', 'красный', 'синий', 'белый', 'черный', 'бежевый'],
                'size': ['размер', 'размеры', 's', 'm', 'l', 'xl', 'см', 'мм', 'мл'],
                'purpose': ['назначение', 'для', 'подходит', 'использование'],
                'style': ['стиль', 'классический', 'современный', 'модерн', 'скандинавский'],
                'room': ['кухня', 'гостиная', 'спальня', 'ванная', 'столовая', 'помещение']
            }
            
            if field_name in field_keywords:
                keywords = field_keywords[field_name]
                has_keyword = any(keyword in original_text for keyword in keywords)
                
                if has_keyword and extracted_value:
                    # Есть ключевое слово и значение извлечено - проверяем релевантность
                    # Простая проверка: есть ли пересечение слов
                    extracted_words = set(extracted_lower.split())
                    original_words = set(original_text.split())
                    intersection = extracted_words & original_words
                    
                    if len(intersection) > 0:
                        return (2, "Адекватное заполнение, соответствует исходному тексту")
                    else:
                        return (1, f"Извлечено значение '{extracted_value}', но оно не совпадает с исходным текстом")
                elif has_keyword and not extracted_value:
                    return (0, f"В исходном тексте есть информация о {field_name}, но поле не заполнено")
                elif not has_keyword and extracted_value:
                    return (1, f"Извлечено значение '{extracted_value}', но в исходном тексте нет явных упоминаний")
                else:
                    return (1, "Нет информации в исходном тексте, поле не заполнено")
        
        # Для остальных полей - если заполнено, считаем адекватным
        return (2, "Адекватное заполнение")
    
    def analyze_product(self, product: Dict[str, Any]) -> Dict[str, Any]:
        """
        Проанализировать один товар
        
        Returns:
            Словарь с оценками для каждого поля
        """
        original_data = product['original_data']
        extracted_data = product['extracted_data']
        
        field_scores = {}
        field_evaluations = {}
        
        fields = [
            'name', 'category', 'material', 'color', 'size', 
            'purpose', 'style', 'room', 'occasion', 'design_details', 
            'features', 'collection', 'quantity'
        ]
        
        for field in fields:
            extracted_value = extracted_data.get(field, '')
            score, reason = self.evaluate_field(field, extracted_value, original_data)
            field_scores[field] = score
            
            # Формируем оценку
            if score == 2:
                evaluation = "адекватное"
            elif score == 1:
                evaluation = "сомнительно"
            else:
                evaluation = "неверно/не заполнено"
            
            field_evaluations[field] = {
                'score': score,
                'evaluation': evaluation,
                'reason': reason,
                'extracted_value': extracted_value,
                'has_original_info': self._check_original_info(field, original_data)
            }
        
        # Общая оценка
        total_score = sum(field_scores.values())
        max_score = len(fields) * 2
        overall_score = (total_score / max_score) * 100 if max_score > 0 else 0
        
        return {
            'product_id': product['product_id'],
            'product_name': product['product_name'],
            'original_text_length': product['original_text_length'],
            'field_evaluations': field_evaluations,
            'total_score': total_score,
            'max_score': max_score,
            'overall_score': round(overall_score, 2),
            'overall_rating': 'отлично' if overall_score >= 80 else 'хорошо' if overall_score >= 60 else 'удовлетворительно' if overall_score >= 40 else 'плохо'
        }
    
    def _check_original_info(self, field_name: str, original_data: Dict[str, Any]) -> bool:
        """Проверить, есть ли информация о поле в исходных данных"""
        original_text = (original_data.get('short', '') + ' ' + original_data.get('text', '')).lower()
        
        field_keywords = {
            'name': ['название', 'товар', 'изделие'],
            'category': ['категория', 'тип', 'вид'],
            'material': ['материал', 'состав', 'хлопок', 'лен', 'керамика'],
            'color': ['цвет', 'окраска', 'красный', 'синий', 'белый'],
            'size': ['размер', 's', 'm', 'l', 'см', 'мм'],
            'purpose': ['назначение', 'для', 'подходит'],
            'style': ['стиль', 'классический', 'современный'],
            'room': ['кухня', 'гостиная', 'спальня', 'ванная'],
            'occasion': ['подарок', 'свадьба', 'праздник'],
            'design_details': ['форма', 'квадратный', 'круглый', 'декор'],
            'features': ['красивый', 'стильный', 'функциональный'],
            'collection': ['коллекция', 'серия'],
            'quantity': ['набор', 'комплект', 'пара', 'штук']
        }
        
        if field_name in field_keywords:
            keywords = field_keywords[field_name]
            return any(keyword in original_text for keyword in keywords)
        
        return False
    
    def _get_relevant_excerpt(self, field_name: str, original_data: Dict[str, Any], context_chars: int = 150) -> str:
        """
        Получить релевантный фрагмент исходного текста для поля
        
        Args:
            field_name: Название поля
            original_data: Исходные данные
            context_chars: Количество символов контекста вокруг найденного ключевого слова
        
        Returns:
            Фрагмент текста с ключевыми словами
        """
        original_text = original_data.get('short', '') + ' ' + original_data.get('text', '')
        original_lower = original_text.lower()
        
        field_keywords = {
            'material': ['материал', 'состав', 'изготовлен', 'хлопок', 'лен', 'керамика', 'стекло', 'дерево', 'фарфор', 'хрусталь'],
            'color': ['цвет', 'окраска', 'оттенок', 'красный', 'синий', 'белый', 'черный', 'бежевый', 'пастельный'],
            'size': ['размер', 'размеры', 's', 'm', 'l', 'xl', 'см', 'мм', 'мл'],
            'purpose': ['назначение', 'для', 'подходит', 'использование', 'сервировка'],
            'style': ['стиль', 'классический', 'современный', 'модерн', 'скандинавский', 'рустик'],
            'room': ['кухня', 'гостиная', 'спальня', 'ванная', 'столовая', 'помещение'],
            'occasion': ['подарок', 'свадьба', 'праздник', 'торжество', 'именины', 'годовщина'],
            'design_details': ['форма', 'квадратный', 'круглый', 'декор', 'каемка', 'узор'],
            'features': ['красивый', 'стильный', 'функциональный', 'элегантный', 'роскошный'],
            'collection': ['коллекция', 'серия'],
            'quantity': ['набор', 'комплект', 'пара', 'штук', 'шт']
        }
        
        if field_name not in field_keywords:
            # Для остальных полей возвращаем начало текста
            return original_text[:200] + ('...' if len(original_text) > 200 else '')
        
        keywords = field_keywords[field_name]
        
        # Ищем первое вхождение ключевого слова
        for keyword in keywords:
            idx = original_lower.find(keyword)
            if idx != -1:
                # Берем контекст вокруг найденного слова
                start = max(0, idx - context_chars)
                end = min(len(original_text), idx + len(keyword) + context_chars)
                excerpt = original_text[start:end]
                
                # Добавляем многоточие если обрезано
                if start > 0:
                    excerpt = '...' + excerpt
                if end < len(original_text):
                    excerpt = excerpt + '...'
                
                return excerpt.strip()
        
        # Если ключевое слово не найдено, возвращаем начало текста
        return original_text[:200] + ('...' if len(original_text) > 200 else '')
    
    def analyze_report(self, report_file: str, limit: int = 40) -> Dict[str, Any]:
        """
        Проанализировать отчет
        
        Args:
            report_file: Путь к Markdown отчету
            limit: Количество товаров для анализа (с наибольшим текстом)
        
        Returns:
            Словарь с результатами анализа
        """
        print(f"Загрузка отчета: {report_file}")
        products = self.parse_report_file(report_file)
        print(f"Найдено товаров: {len(products)}")
        
        # Сортируем по длине исходного текста и берем топ-N
        products_sorted = sorted(products, key=lambda x: x['original_text_length'], reverse=True)
        products_to_analyze = products_sorted[:limit]
        
        print(f"Анализируем {len(products_to_analyze)} товаров с наибольшим текстом...")
        print()
        
        analysis_results = []
        
        for i, product in enumerate(products_to_analyze, 1):
            print(f"[{i}/{len(products_to_analyze)}] Анализ товара #{product['product_id']}: {product['product_name'][:50]}...")
            result = self.analyze_product(product)
            analysis_results.append(result)
        
        # Статистика
        total_products = len(analysis_results)
        total_fields = total_products * 13
        
        score_distribution = {2: 0, 1: 0, 0: 0}
        field_statistics = {field: {2: 0, 1: 0, 0: 0} for field in [
            'name', 'category', 'material', 'color', 'size', 
            'purpose', 'style', 'room', 'occasion', 'design_details', 
            'features', 'collection', 'quantity'
        ]}
        
        for result in analysis_results:
            for field, eval_data in result['field_evaluations'].items():
                score = eval_data['score']
                score_distribution[score] += 1
                field_statistics[field][score] += 1
        
        overall_scores = [r['overall_score'] for r in analysis_results]
        avg_overall_score = sum(overall_scores) / len(overall_scores) if overall_scores else 0
        
        # Собираем проблемные случаи (оценка 0 или 1)
        problematic_cases = []
        critical_cases = []  # Случаи с оценкой 0
        
        for result in analysis_results:
            # Находим исходные данные для этого товара
            product = next((p for p in products_to_analyze if str(p['product_id']) == str(result['product_id'])), None)
            
            if not product:
                continue
            
            problematic_fields = []
            critical_fields = []  # Поля с оценкой 0
            
            for field, eval_data in result['field_evaluations'].items():
                if eval_data['score'] < 2:  # Проблемные поля (0 или 1)
                    field_info = {
                        'field': field,
                        'score': eval_data['score'],
                        'evaluation': eval_data['evaluation'],
                        'reason': eval_data.get('reason', 'Причина не указана'),
                        'extracted_value': eval_data['extracted_value'],
                        'has_original_info': eval_data['has_original_info'],
                        'original_text_excerpt': self._get_relevant_excerpt(field, product['original_data'], context_chars=100)
                    }
                    problematic_fields.append(field_info)
                    
                    if eval_data['score'] == 0:
                        critical_fields.append(field_info)
            
            if problematic_fields:
                case_data = {
                    'product_id': result['product_id'],
                    'product_name': result['product_name'],
                    'overall_score': result['overall_score'],
                    'problematic_fields': problematic_fields
                }
                problematic_cases.append(case_data)
                
                # Если есть критические поля (оценка 0), добавляем в отдельный список с полным текстом
                if critical_fields:
                    critical_cases.append({
                        'product_id': result['product_id'],
                        'product_name': result['product_name'],
                        'overall_score': result['overall_score'],
                        'critical_fields': critical_fields,
                        'original_data': {
                            'name': product['original_data'].get('name', ''),
                            'short': product['original_data'].get('short', ''),
                            'text': product['original_data'].get('text', ''),
                            'category': product['original_data'].get('category', '')
                        }
                    })
        
        summary = {
            'analysis_date': datetime.now().isoformat(),
            'report_file': report_file,
            'total_analyzed': total_products,
            'total_fields': total_fields,
            'score_distribution': {
                'adequate': score_distribution[2],
                'doubtful': score_distribution[1],
                'incorrect': score_distribution[0]
            },
            'score_percentages': {
                'adequate': round((score_distribution[2] / total_fields) * 100, 2) if total_fields > 0 else 0,
                'doubtful': round((score_distribution[1] / total_fields) * 100, 2) if total_fields > 0 else 0,
                'incorrect': round((score_distribution[0] / total_fields) * 100, 2) if total_fields > 0 else 0
            },
            'average_overall_score': round(avg_overall_score, 2),
            'problematic_cases_count': len(problematic_cases),
            'critical_cases_count': len(critical_cases),
            'problematic_cases': problematic_cases,
            'critical_cases': critical_cases
        }
        
        return summary
    
    def save_analysis(self, analysis: Dict[str, Any], output_file: str):
        """Сохранить результаты анализа"""
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(analysis, f, ensure_ascii=False, indent=2)
        
        print(f"\nРезультаты анализа сохранены: {output_path}")
    
    def save_markdown_report(self, analysis: Dict[str, Any], output_file: str):
        """Сохранить результаты анализа в Markdown формате"""
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            # Заголовок
            f.write("=" * 100 + "\n")
            f.write("АНАЛИЗ КАЧЕСТВА ИЗВЛЕЧЕНИЯ ХАРАКТЕРИСТИК ТОВАРОВ\n")
            f.write("=" * 100 + "\n\n")
            
            # Общая статистика
            f.write("## ОБЩАЯ СТАТИСТИКА\n\n")
            f.write(f"**Дата анализа:** {analysis['analysis_date']}\n")
            f.write(f"**Исходный отчет:** {analysis['report_file']}\n")
            f.write(f"**Проанализировано товаров:** {analysis['total_analyzed']}\n")
            f.write(f"**Всего полей:** {analysis['total_fields']}\n\n")
            
            # Распределение оценок
            f.write("### Распределение оценок\n\n")
            f.write(f"- **Адекватное заполнение (2):** {analysis['score_distribution']['adequate']} "
                   f"({analysis['score_percentages']['adequate']}%)\n")
            f.write(f"- **Сомнительно (1):** {analysis['score_distribution']['doubtful']} "
                   f"({analysis['score_percentages']['doubtful']}%)\n")
            f.write(f"- **Неверно/не заполнено (0):** {analysis['score_distribution']['incorrect']} "
                   f"({analysis['score_percentages']['incorrect']}%)\n\n")
            
            f.write(f"**Средняя общая оценка:** {analysis['average_overall_score']}%\n\n")
            f.write(f"**Проблемных случаев найдено:** {analysis.get('problematic_cases_count', 0)}\n")
            f.write(f"**Критических случаев (оценка 0):** {analysis.get('critical_cases_count', 0)}\n\n")
            
            f.write("=" * 100 + "\n\n")
            
            # Критические случаи (оценка 0)
            critical_cases = analysis.get('critical_cases', [])
            if critical_cases:
                f.write("## КРИТИЧЕСКИЕ СЛУЧАИ (Оценка 0)\n\n")
                f.write("**Внимание:** Эти случаи требуют особого внимания - поля не заполнены или заполнены неверно.\n\n")
                
                for i, case in enumerate(critical_cases, 1):
                    f.write("=" * 100 + "\n")
                    f.write(f"### Критический случай #{i}: Товар ID {case['product_id']}\n\n")
                    f.write(f"**Название:** {case['product_name']}\n")
                    f.write(f"**Общая оценка:** {case['overall_score']}%\n\n")
                    
                    f.write("**Критические поля:**\n\n")
                    
                    for field_data in case['critical_fields']:
                        f.write(f"#### Поле: `{field_data['field']}`\n\n")
                        f.write(f"- **Оценка:** {field_data['score']} ({field_data['evaluation']})\n")
                        f.write(f"- **Причина:** {field_data['reason']}\n")
                        f.write(f"- **Извлеченное значение:** `{field_data['extracted_value'] if field_data['extracted_value'] else '(пусто)'}`\n")
                        f.write(f"- **Информация в исходном тексте:** {'Да' if field_data['has_original_info'] else 'Нет'}\n\n")
                    
                    # Полное содержимое исходных данных
                    f.write("**Полное содержимое исходных данных:**\n\n")
                    original = case['original_data']
                    
                    if original.get('name'):
                        f.write(f"**Name:**\n```\n{self._wrap_text_for_markdown(original['name'], max_width=100)}\n```\n\n")
                    
                    if original.get('short'):
                        f.write(f"**Short:**\n```\n{self._wrap_text_for_markdown(original['short'], max_width=100)}\n```\n\n")
                    
                    if original.get('text'):
                        f.write(f"**Text:**\n```\n{self._wrap_text_for_markdown(original['text'], max_width=100)}\n```\n\n")
                    
                    if original.get('category'):
                        f.write(f"**Category:** {original['category']}\n\n")
                    
                    f.write("\n" + "-" * 100 + "\n\n")
                
                f.write("=" * 100 + "\n\n")
            
            # Проблемные случаи (оценка 0 или 1)
            f.write("## ПРОБЛЕМНЫЕ СЛУЧАИ (Оценка 0 или 1)\n\n")
            
            problematic_cases = analysis.get('problematic_cases', [])
            if not problematic_cases:
                f.write("Проблемных случаев не найдено.\n")
            else:
                for i, case in enumerate(problematic_cases, 1):
                    f.write("=" * 100 + "\n")
                    f.write(f"### Случай #{i}: Товар ID {case['product_id']}\n\n")
                    f.write(f"**Название:** {case['product_name']}\n")
                    f.write(f"**Общая оценка:** {case['overall_score']}%\n\n")
                    
                    f.write("**Проблемные поля:**\n\n")
                    
                    for field_data in case['problematic_fields']:
                        f.write(f"#### Поле: `{field_data['field']}`\n\n")
                        f.write(f"- **Оценка:** {field_data['score']} ({field_data['evaluation']})\n")
                        f.write(f"- **Причина:** {field_data.get('reason', 'Причина не указана')}\n")
                        f.write(f"- **Извлеченное значение:** `{field_data['extracted_value'] if field_data['extracted_value'] else '(пусто)'}`\n")
                        f.write(f"- **Информация в исходном тексте:** {'Да' if field_data['has_original_info'] else 'Нет'}\n")
                        
                        if field_data['original_text_excerpt']:
                            f.write(f"- **Релевантный фрагмент исходного текста:**\n\n")
                            # Форматируем текст с переносами по 100 символов
                            excerpt = field_data['original_text_excerpt']
                            wrapped_excerpt = self._wrap_text_for_markdown(excerpt, max_width=100)
                            f.write(f"  ```\n  {wrapped_excerpt}\n  ```\n\n")
                        else:
                            f.write("\n")
                    
                    f.write("\n" + "-" * 100 + "\n\n")
        
        print(f"\nMarkdown отчет сохранен: {output_path}")
    
    def _wrap_text_for_markdown(self, text: str, max_width: int = 100) -> str:
        """
        Переносить текст на новую строку, если он превышает max_width символов
        
        Args:
            text: Текст для переноса
            max_width: Максимальная ширина строки
            
        Returns:
            Текст с переносами строк
        """
        if not text:
            return ""
        
        # Если текст помещается в одну строку, возвращаем как есть
        if len(text) <= max_width:
            return text
        
        words = text.split()
        lines = []
        current_line = ""
        
        for word in words:
            # Проверяем, поместится ли слово на текущей строке
            if len(current_line) + len(word) + 1 <= max_width:
                if current_line:
                    current_line += " " + word
                else:
                    current_line = word
            else:
                # Сохраняем текущую строку и начинаем новую
                if current_line:
                    lines.append(current_line)
                current_line = word
        
        # Добавляем последнюю строку
        if current_line:
            lines.append(current_line)
        
        return "\n  ".join(lines)
    
    def print_summary(self, analysis: Dict[str, Any]):
        """Вывести краткую сводку анализа"""
        print("\n" + "=" * 100)
        print("СВОДКА АНАЛИЗА КАЧЕСТВА ИЗВЛЕЧЕНИЯ")
        print("=" * 100)
        print(f"Проанализировано товаров: {analysis['total_analyzed']}")
        print(f"Всего полей: {analysis['total_fields']}")
        print()
        print("РАСПРЕДЕЛЕНИЕ ОЦЕНОК:")
        print(f"  Адекватное заполнение (2): {analysis['score_distribution']['adequate']} ({analysis['score_percentages']['adequate']}%)")
        print(f"  Сомнительно (1):           {analysis['score_distribution']['doubtful']} ({analysis['score_percentages']['doubtful']}%)")
        print(f"  Неверно/не заполнено (0):  {analysis['score_distribution']['incorrect']} ({analysis['score_percentages']['incorrect']}%)")
        print()
        print(f"Средняя общая оценка: {analysis['average_overall_score']}%")
        print()
        print(f"Проблемных случаев найдено: {analysis.get('problematic_cases_count', len(analysis.get('problematic_cases', [])))}")
        print("=" * 100)


def main():
    parser = argparse.ArgumentParser(description='Анализ качества извлечения характеристик')
    parser.add_argument('report_file', help='Путь к Markdown отчету')
    parser.add_argument('--limit', type=int, default=40, help='Количество товаров для анализа (с наибольшим текстом)')
    parser.add_argument('--output', help='Файл для сохранения результатов анализа (JSON)')
    parser.add_argument('--markdown', action='store_true', help='Сохранить также Markdown отчет')
    
    args = parser.parse_args()
    
    analyzer = ExtractionQualityAnalyzer()
    
    # Анализируем
    analysis = analyzer.analyze_report(args.report_file, limit=args.limit)
    
    # Выводим сводку
    analyzer.print_summary(analysis)
    
    # Сохраняем результаты
    if args.output:
        analyzer.save_analysis(analysis, args.output)
        if args.markdown:
            md_output = Path(args.output).with_suffix('.md')
            analyzer.save_markdown_report(analysis, str(md_output))
    else:
        # Автоматическое имя файла
        report_path = Path(args.report_file)
        output_file = report_path.parent / f"{report_path.stem}_quality_analysis.json"
        analyzer.save_analysis(analysis, str(output_file))
        if args.markdown:
            md_output = report_path.parent / f"{report_path.stem}_quality_analysis.md"
            analyzer.save_markdown_report(analysis, str(md_output))


if __name__ == "__main__":
    main()

