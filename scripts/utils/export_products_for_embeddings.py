#!/usr/bin/env python3
"""
Скрипт для экспорта товаров из БД с полями shorts, text и структурированным текстом
для коллекции product_embeddings_full_characteristics
"""

import os
import sys
import json
import argparse
import logging
import re
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path
from dotenv import load_dotenv
import pymysql
from pymysql.cursors import DictCursor

# Загружаем переменные
load_dotenv()

# Добавляем путь к scripts
scripts_path = os.path.join(os.path.dirname(__file__), '..')
if scripts_path not in sys.path:
    sys.path.insert(0, scripts_path)

# Импортируем функцию структурирования
try:
    from scripts.core.product_text_structure import structure_product_text
except ImportError:
    # Fallback для прямого импорта
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'yandexgpt'))
    from scripts.core.product_text_structure import structure_product_text

RESULTS_DIR = Path(__file__).parent.parent.parent / 'results'
RESULTS_DIR.mkdir(exist_ok=True)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ProductsExporter:
    """Экспорт товаров с структурированным текстом"""
    
    @staticmethod
    def clean_html(text: str) -> str:
        """Очистить HTML-теги и преобразовать в обычный текст с переносами строк"""
        if not text:
            return ""
        
        # Заменяем HTML-теги переноса строк на обычные переносы
        text = text.replace('<br>', '\n').replace('<br/>', '\n').replace('<br />', '\n')
        text = text.replace('<BR>', '\n').replace('<BR/>', '\n').replace('<BR />', '\n')
        
        # Заменяем закрывающие теги параграфов на переносы строк
        text = text.replace('</p>', '\n').replace('</P>', '\n')
        text = text.replace('</div>', '\n').replace('</DIV>', '\n')
        
        # Удаляем все остальные HTML-теги
        text = re.sub(r'<[^>]+>', '', text)
        
        # Удаляем множественные пробелы и переносы
        text = re.sub(r'[ \t]+', ' ', text)  # Множественные пробелы в один
        text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)  # Множественные переносы в два
        text = re.sub(r'\r\n', '\n', text)  # Унифицируем переносы
        
        # Убираем пробелы в начале и конце строк
        lines = [line.strip() for line in text.split('\n')]
        text = '\n'.join(lines)
        
        # Удаляем пробелы в начале и конце всего текста
        text = text.strip()
        
        return text
    
    def __init__(self):
        # MySQL конфигурация
        self.db_config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': int(os.getenv('DB_PORT', 3306)),
            'user': os.getenv('DB_USER', 'root'),
            'password': os.getenv('DB_PASSWORD', 'kultura_password'),
            'database': os.getenv('DB_NAME', 'kultura'),
            'charset': 'utf8mb4',
            'cursorclass': DictCursor
        }
        self.db_connection = None
    
    def connect_to_database(self) -> bool:
        """Подключиться к MySQL"""
        try:
            self.db_connection = pymysql.connect(**self.db_config)
            logger.info("[DB] Подключение к MySQL установлено")
            return True
        except Exception as e:
            logger.error(f"[ERROR] Ошибка подключения к MySQL: {e}")
            return False
    
    def load_extracted_characteristics(self) -> Dict[int, Dict[str, Any]]:
        """Загрузить извлеченные характеристики из JSON"""
        # Ищем последний файл с характеристиками
        cache_file = RESULTS_DIR / 'extracted_characteristics_cache.json'
        if cache_file.exists():
            logger.info(f"[CHARACTERISTICS] Используется кэш: {cache_file}")
            with open(cache_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                products = data.get('products', {})
                # Преобразуем ключи в int
                return {int(k): v for k, v in products.items()}
        else:
            # Ищем последний файл с датой
            extracted_files = list(RESULTS_DIR.glob('extracted_characteristics_*.json'))
            if extracted_files:
                extracted_files.sort(reverse=True)
                latest_file = extracted_files[0]
                logger.info(f"[CHARACTERISTICS] Используется файл: {latest_file}")
                with open(latest_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    products = data.get('products', {})
                    return {int(k): v for k, v in products.items()}
            else:
                logger.warning("[CHARACTERISTICS] Файл с характеристиками не найден. Будут использованы только данные из БД.")
                return {}
    
    def load_products_from_db(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Загрузить товары из БД"""
        if not self.db_connection and not self.connect_to_database():
            return []
        
        try:
            cursor = self.db_connection.cursor()
            
            # Получаем товары с категориями
            query = """
            SELECT 
                c.id,
                c.name,
                c.short,
                c.text,
                cat.name AS category_name
            FROM catalog c
            LEFT JOIN category cat ON c.category_id = cat.id
            WHERE c.name IS NOT NULL AND c.name != ''
            ORDER BY c.id
            """
            
            if limit:
                query += f" LIMIT {limit}"
            
            cursor.execute(query)
            products = cursor.fetchall()
            
            logger.info(f"[DB] Загружено {len(products)} товаров из БД")
            return products
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка загрузки товаров: {e}")
            return []
    
    def export_products(self, limit: Optional[int] = None, output_file: Optional[str] = None) -> None:
        """Экспортировать товары с структурированным текстом"""
        logger.info("=" * 80)
        logger.info("ЭКСПОРТ ТОВАРОВ ДЛЯ КОЛЛЕКЦИИ product_embeddings_full_characteristics")
        logger.info("=" * 80)
        
        # Загружаем характеристики
        characteristics_map = self.load_extracted_characteristics()
        logger.info(f"[CHARACTERISTICS] Загружено {len(characteristics_map)} товаров с характеристиками")
        
        # Загружаем товары из БД
        products = self.load_products_from_db(limit)
        
        if not products:
            logger.error("[ERROR] Не удалось загрузить товары из БД")
            return
        
        # Формируем результат
        export_data = []
        
        for product in products:
            product_id = product.get('id')
            if not product_id:
                continue
            
            # Получаем характеристики для этого товара
            char = characteristics_map.get(product_id, {})
            
            # Формируем структурированный текст для full_characteristics
            # Используем характеристики из extracted_characteristics.json
            structured_text = structure_product_text({
                'category': char.get('category', '') or product.get('category_name', ''),
                'name': char.get('name', '') or product.get('name', ''),
                'material': char.get('material', ''),
                'color': char.get('color', ''),
                'size': char.get('size', '')
            })
            
            # Очищаем HTML из полей short и text
            short_clean = self.clean_html(product.get('short', ''))
            text_clean = self.clean_html(product.get('text', ''))
            
            export_item = {
                'product_id': product_id,
                'product_name': product.get('name', ''),
                'category_name': product.get('category_name', ''),
                'short': short_clean,
                'text': text_clean,
                'structured_text': structured_text,
                'extracted_characteristics': {
                    'category': char.get('category', ''),
                    'name': char.get('name', ''),
                    'material': char.get('material', ''),
                    'color': char.get('color', ''),
                    'size': char.get('size', ''),
                    'purpose': char.get('purpose', ''),
                    'style': char.get('style', ''),
                    'room': char.get('room', '')
                } if char else {}
            }
            
            export_data.append(export_item)
        
        # Сохраняем результат
        if not output_file:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = f"products_export_full_characteristics_{timestamp}.json"
        
        output_path = RESULTS_DIR / output_file
        
        result = {
            'export_date': datetime.now().isoformat(),
            'collection': 'product_embeddings_full_characteristics',
            'total_products': len(export_data),
            'products': export_data
        }
        
        # Сохраняем в читаемом формате с разбивкой строк по 100 символов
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
            key_indent = indent + 2  # Отступ для ключей
            value_indent = indent + 4  # Отступ для значений
            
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
                                # Учитываем, что первая строка будет иметь отступ + '"ключ": "', примерно 15 символов
                                # Последующие строки имеют отступ примерно 6 символов
                                # Поэтому для первой строки доступно меньше символов
                                if not all_wrapped_lines:
                                    # Первая строка - учитываем префикс '"ключ": "'
                                    first_line_width = line_width - len(f'{indent_str}  "{key}": "')
                                    wrapped = wrap_text(orig_line, max_line_width=first_line_width)
                                else:
                                    # Последующие строки - учитываем только отступ
                                    subsequent_width = line_width - len(f'{indent_str}    ')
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
                                # Первая строка: line_width - prefix_len
                                # Последующие: line_width - len(indent_str) - 4 (отступ для продолжения)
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
        
        with open(output_path, 'w', encoding='utf-8') as f:
            formatted_json = format_json_readable(result, indent=0, line_width=100)
            f.write(formatted_json)
        
        logger.info(f"[EXPORT] Экспортировано {len(export_data)} товаров в {output_path}")
        print(f"\n✅ Экспорт завершен: {output_path}")
        print(f"   Всего товаров: {len(export_data)}")
        print(f"   С характеристиками: {sum(1 for p in export_data if p.get('extracted_characteristics'))}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Экспорт товаров с структурированным текстом для full_characteristics')
    parser.add_argument('--limit', type=int, help='Ограничить количество товаров')
    parser.add_argument('--output', type=str, help='Имя выходного файла')
    
    args = parser.parse_args()
    
    exporter = ProductsExporter()
    exporter.export_products(limit=args.limit, output_file=args.output)

