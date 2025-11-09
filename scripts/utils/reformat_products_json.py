#!/usr/bin/env python3
"""
Скрипт для переформатирования JSON файла с разбивкой длинных строк по 100 символов
Использует экспортный скрипт для пересоздания файла с правильным форматированием
"""

import os
import sys
import json
import argparse
import logging
from pathlib import Path
from typing import List, Dict, Any

# Добавляем путь к scripts
scripts_path = os.path.join(os.path.dirname(__file__), '..')
if scripts_path not in sys.path:
    sys.path.insert(0, scripts_path)

# Импортируем экспортер
sys.path.insert(0, os.path.dirname(__file__))
from export_products_for_embeddings import ProductsExporter

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def wrap_text(text: str, max_line_width: int = 100) -> List[str]:
    """Разбивает текст на строки заданной ширины (без учета отступов)"""
    if not text:
        return ['']
    
    lines = []
    current_line = ''
    
    # Разбиваем по словам
    words = text.split()
    
    for word in words:
        # Проверяем, поместится ли слово в текущую строку
        if current_line:
            test_line = current_line + ' ' + word
        else:
            test_line = word
        
        if len(test_line) <= max_line_width:
            current_line = test_line
        else:
            # Сохраняем текущую строку и начинаем новую
            if current_line:
                lines.append(current_line)
            current_line = word
    
    # Добавляем последнюю строку
    if current_line:
        lines.append(current_line)
    
    return lines

def format_json_readable(obj, indent=0, line_width=100):
    """Форматирует JSON с разбивкой длинных строк на 100 символов"""
    indent_str = ' ' * indent
    
    if isinstance(obj, dict):
        lines = ['{']
        items = list(obj.items())
        for i, (key, value) in enumerate(items):
            comma = ',' if i < len(items) - 1 else ''
            
            if isinstance(value, str):
                # Для строковых полей разбиваем на строки по 100 символов
                # Сначала обрабатываем исходные переносы строк
                value_lines = value.split('\n')
                
                if len(value_lines) > 1 or key in ['short', 'text', 'structured_text']:
                    # Многострочная строка или специальные поля
                    all_wrapped_lines = []
                    
                    for orig_line in value_lines:
                        # Разбиваем каждую исходную строку на строки по 100 символов
                        # Учитываем отступы при расчете доступной ширины
                        if not all_wrapped_lines:
                            # Первая строка - учитываем префикс '"ключ": "'
                            prefix = f'{indent_str}  "{key}": "'
                            first_line_width = max(20, line_width - len(prefix))
                            wrapped = wrap_text(orig_line, max_line_width=first_line_width)
                        else:
                            # Последующие строки - учитываем отступ для продолжения
                            continuation_indent = len(f'{indent_str}    ')
                            subsequent_width = max(20, line_width - continuation_indent)
                            wrapped = wrap_text(orig_line, max_line_width=subsequent_width)
                        all_wrapped_lines.extend(wrapped)
                    
                    # Формируем многострочную строку
                    lines.append(f'{indent_str}  "{key}": "{all_wrapped_lines[0]}')
                    
                    # Промежуточные строки
                    for wrapped_line in all_wrapped_lines[1:-1]:
                        lines.append(f'{indent_str}    {wrapped_line}')
                    
                    # Последняя строка - закрываем кавычки
                    if len(all_wrapped_lines) > 1:
                        lines.append(f'{indent_str}    {all_wrapped_lines[-1]}"{comma}')
                    else:
                        lines[-1] = lines[-1] + f'"{comma}'
                else:
                    # Однострочная строка - проверяем длину с учетом отступа и ключа
                    prefix_len = len(f'{indent_str}  "{key}": "')
                    if len(value) + prefix_len > line_width:
                        # Разбиваем длинную строку
                        first_line_width = line_width - prefix_len
                        wrapped = wrap_text(value, max_line_width=first_line_width)
                        lines.append(f'{indent_str}  "{key}": "{wrapped[0]}')
                        for wrapped_line in wrapped[1:-1]:
                            lines.append(f'{indent_str}    {wrapped_line}')
                        if len(wrapped) > 1:
                            lines.append(f'{indent_str}    {wrapped[-1]}"{comma}')
                        else:
                            lines[-1] = lines[-1] + f'"{comma}'
                    else:
                        # Короткая строка - обычный формат
                        json_value = json.dumps(value, ensure_ascii=False)
                        lines.append(f'{indent_str}  "{key}": {json_value}{comma}')
            elif isinstance(value, (dict, list)):
                formatted = format_json_readable(value, indent + 2, line_width)
                lines.append(f'{indent_str}  "{key}": {formatted}{comma}')
            else:
                # Обычное значение
                json_value = json.dumps(value, ensure_ascii=False)
                lines.append(f'{indent_str}  "{key}": {json_value}{comma}')
        
        lines.append(f'{indent_str}}}')
        return '\n'.join(lines)
    
    elif isinstance(obj, list):
        if not obj:
            return '[]'
        lines = ['[']
        for i, item in enumerate(obj):
            comma = ',' if i < len(obj) - 1 else ''
            formatted = format_json_readable(item, indent + 2, line_width)
            lines.append(f'{indent_str}  {formatted}{comma}')
        lines.append(f'{indent_str}]')
        return '\n'.join(lines)
    
    else:
        return json.dumps(obj, ensure_ascii=False)

def fix_json_with_newlines(content: str) -> str:
    """Исправляет JSON с настоящими переносами строк внутри строковых значений"""
    import re
    
    # Строим строку построчно, отслеживая, находимся ли мы внутри строкового значения
    lines = content.split('\n')
    fixed_lines = []
    in_string = False
    escape_next = False
    string_start_indent = 0
    
    i = 0
    while i < len(lines):
        line = lines[i]
        line_stripped = line.strip()
        
        # Проверяем начало строкового значения: "key": "
        if not in_string:
            # Ищем начало строкового значения для special полей
            for field in ['short', 'text', 'structured_text']:
                pattern = f'"{field}":\\s*"'
                if re.search(pattern, line):
                    # Находим начало строки после открывающей кавычки
                    match = re.search(pattern, line)
                    if match:
                        in_string = True
                        string_start_indent = len(line) - len(line.lstrip())
                        # Оставляем эту строку как есть, но отмечаем, что мы в строке
                        fixed_lines.append(line)
                        break
            else:
                # Обычная строка
                fixed_lines.append(line)
        else:
            # Мы внутри строкового значения
            # Проверяем, заканчивается ли строка закрывающей кавычкой
            if '"' in line_stripped and not escape_next:
                # Находим позицию закрывающей кавычки
                quote_pos = line.find('"', line.find('"') + 1) if line.count('"') > 0 else -1
                if quote_pos >= 0:
                    # Строка заканчивается, заменяем перенос на \n
                    # Все строки между началом и этой строкой - это содержимое строки
                    # Заменяем переносы в предыдущих строках
                    # Первую строку уже добавили, теперь добавляем продолжение
                    continuation = line[:quote_pos].lstrip()
                    if continuation:
                        # Экранируем перенос строки
                        fixed_lines[-1] = fixed_lines[-1].rstrip() + '\\n' + continuation
                    fixed_lines.append(line[quote_pos:])
                    in_string = False
                    string_start_indent = 0
                else:
                    # Продолжение строки - заменяем перенос на \n
                    continuation = line.lstrip()
                    if continuation:
                        fixed_lines[-1] = fixed_lines[-1].rstrip() + '\\n' + continuation
                    else:
                        # Пустая строка - тоже экранируем
                        fixed_lines[-1] = fixed_lines[-1].rstrip() + '\\n'
            else:
                # Продолжение строки
                continuation = line.lstrip()
                if continuation:
                    fixed_lines[-1] = fixed_lines[-1].rstrip() + '\\n' + continuation
                else:
                    fixed_lines[-1] = fixed_lines[-1].rstrip() + '\\n'
        
        escape_next = line.endswith('\\')
        i += 1
    
    return '\n'.join(fixed_lines)

def reformat_json_file(input_file: str, output_file: str):
    """Переформатировать JSON файл, используя экспортный скрипт для пересоздания"""
    logger.info(f"Переформатирование файла: {input_file}")
    logger.info("Используется экспортный скрипт для пересоздания файла с правильным форматированием...")
    
    # Используем экспортный скрипт напрямую
    # Он загрузит данные из БД и переформатирует их
    exporter = ProductsExporter()
    
    # Определяем лимит из исходного файла (если указан)
    # Но для полного файла лимит не нужен
    logger.info("Загрузка всех товаров из БД...")
    
    # Экспортер добавляет RESULTS_DIR к имени файла
    # Если указан полный путь, извлекаем только имя файла
    output_path = Path(output_file)
    if output_path.is_absolute() or 'results/' in str(output_file) or 'results\\' in str(output_file):
        # Извлекаем только имя файла
        final_output = output_path.name
    else:
        # Уже только имя файла
        final_output = output_file
    
    # Экспортируем в указанный файл
    exporter.export_products(limit=None, output_file=final_output)
    
    logger.info(f"✅ Файл переформатирован: {final_output}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Переформатировать JSON файл с разбивкой строк по 100 символов')
    parser.add_argument('--input', required=True, help='Входной JSON файл')
    parser.add_argument('--output', help='Выходной файл (по умолчанию: input_reformatted.json)')
    
    args = parser.parse_args()
    
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Ошибка: Файл {args.input} не найден")
        exit(1)
    
    if args.output:
        output_path = Path(args.output)
    else:
        # Создаем имя выходного файла на основе входного
        output_path = input_path.parent / f"{input_path.stem}_reformatted{input_path.suffix}"
    
    reformat_json_file(str(input_path), str(output_path))

