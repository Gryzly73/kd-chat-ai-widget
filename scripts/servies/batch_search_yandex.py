#!/usr/bin/env python3
"""
Пакетный поиск товаров через YandexGPT Embeddings с выводом в текстовый файл
Читает запросы из sample_queries.json и сохраняет результаты в текстовый файл
"""

import os
import sys
import asyncio
import json
import logging
from datetime import datetime
from typing import List, Dict, Any
from dotenv import load_dotenv

# Загружаем переменные из .env файла
load_dotenv()

# Добавить путь к backend для импорта AI сервиса
backend_path = os.path.join(os.path.dirname(__file__), 'backend')
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

# Добавить путь к scripts для импорта универсального сервиса
scripts_path = os.path.dirname(__file__)
if scripts_path not in sys.path:
    sys.path.insert(0, scripts_path)

from backend.app.services.ai_service import AIService
from scripts.core.universal_embedding_service import UniversalEmbeddingService
from scripts.search_products_yandex import YandexGPTProductSearch

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class YandexGPTBatchSearch:
    """Пакетный поиск с YandexGPT и выводом в файл"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        self.qdrant_url = qdrant_url
        self.searcher = YandexGPTProductSearch(qdrant_url)
        self.results = []
        
    def load_queries_from_file(self, file_path: str) -> List[str]:
        """Загрузить запросы из JSON файла"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                queries = json.load(f)
            
            if not isinstance(queries, list):
                raise ValueError("Файл должен содержать массив строк")
            
            logger.info(f"[LOAD] Загружено {len(queries)} запросов из файла {file_path}")
            return queries
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка загрузки файла {file_path}: {e}")
            return []
    
    async def process_query(self, query: str, query_index: int, total_queries: int) -> Dict[str, Any]:
        """Обработать один запрос"""
        try:
            logger.info(f"[{query_index:3d}/{total_queries}] Запрос: {query}")
            
            # Выполняем поиск
            results = await self.searcher.search_similar_products(query, limit=5)
            
            # Форматируем результат
            formatted_results = []
            for i, result in enumerate(results, 1):
                payload = result.get('payload', {})
                score = result.get('score', 0)
                
                formatted_result = {
                    'rank': i,
                    'product_id': payload.get('product_id', 'N/A'),
                    'field_name': payload.get('field_name', 'N/A'),
                    'chunk_index': payload.get('chunk_index', 'N/A'),
                    'similarity_score': round(score, 4),
                    'text_preview': payload.get('chunk_text', 'N/A')[:100] + '...' if len(payload.get('chunk_text', '')) > 100 else payload.get('chunk_text', 'N/A'),
                    'embedding_type': payload.get('embedding_type', 'N/A'),
                    'generated_at': payload.get('generated_at', 'N/A')
                }
                formatted_results.append(formatted_result)
            
            return {
                'query': query,
                'query_index': query_index,
                'results_count': len(results),
                'results': formatted_results,
                'processed_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка обработки запроса '{query}': {e}")
            return {
                'query': query,
                'query_index': query_index,
                'results_count': 0,
                'results': [],
                'error': str(e),
                'processed_at': datetime.now().isoformat()
            }
    
    async def run_batch_search(self, queries: List[str]) -> List[Dict[str, Any]]:
        """Выполнить пакетный поиск"""
        logger.info(f"[BATCH] Начинаем обработку {len(queries)} запросов через YandexGPT")
        
        results = []
        for i, query in enumerate(queries, 1):
            result = await self.process_query(query, i, len(queries))
            results.append(result)
            
            # Пауза между запросами для избежания rate limiting
            await asyncio.sleep(0.5)
        
        logger.info(f"[BATCH] Обработка завершена. Обработано {len(results)} запросов")
        return results
    
    def save_results_to_file(self, results: List[Dict[str, Any]], output_file: str):
        """Сохранить результаты в текстовый файл"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            if not output_file.endswith('.txt'):
                output_file = f"{output_file}_{timestamp}.txt"
            
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write("="*80 + "\n")
                f.write("РЕЗУЛЬТАТЫ ПАКЕТНОГО ПОИСКА ТОВАРОВ ЧЕРЕЗ YANDEXGPT\n")
                f.write("="*80 + "\n")
                f.write(f"Дата и время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Qdrant URL: {self.qdrant_url}\n")
                f.write(f"Коллекция: product_embeddings_yandex\n")
                f.write(f"Всего запросов: {len(results)}\n")
                f.write(f"Метод эмбеддингов: YandexGPT Embeddings\n")
                f.write("="*80 + "\n\n")
                
                total_found = 0
                successful_queries = 0
                
                for result in results:
                    f.write(f"ЗАПРОС #{result['query_index']}: {result['query']}\n")
                    f.write("-" * 60 + "\n")
                    
                    if 'error' in result:
                        f.write(f"[ОШИБКА] {result['error']}\n")
                    else:
                        successful_queries += 1
                        total_found += result['results_count']
                        
                        if result['results_count'] == 0:
                            f.write("[РЕЗУЛЬТАТ] Товары не найдены\n")
                        else:
                            f.write(f"[РЕЗУЛЬТАТ] Найдено товаров: {result['results_count']}\n\n")
                            
                            for item in result['results']:
                                f.write(f"  {item['rank']}. ID: {item['product_id']} | ")
                                f.write(f"Схожесть: {item['similarity_score']} | ")
                                f.write(f"Поле: {item['field_name']} | ")
                                f.write(f"Чанк: {item['chunk_index']}\n")
                                f.write(f"     Текст: {item['text_preview']}\n")
                                f.write(f"     Тип эмбединга: {item['embedding_type']}\n\n")
                    
                    f.write("\n" + "="*80 + "\n\n")
                
                # Итоговая статистика
                f.write("ИТОГОВАЯ СТАТИСТИКА YANDEXGPT\n")
                f.write("="*80 + "\n")
                f.write(f"Всего запросов: {len(results)}\n")
                f.write(f"Успешных запросов: {successful_queries}\n")
                f.write(f"Неудачных запросов: {len(results) - successful_queries}\n")
                f.write(f"Всего найдено товаров: {total_found}\n")
                f.write(f"Среднее количество товаров на запрос: {total_found / max(successful_queries, 1):.2f}\n")
                f.write(f"Процент успешных запросов: {(successful_queries / len(results)) * 100:.1f}%\n")
                f.write("="*80 + "\n")
            
            logger.info(f"[SAVE] Результаты сохранены в файл: {output_file}")
            return output_file
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка сохранения в файл {output_file}: {e}")
            return None

async def main():
    """Главная функция"""
    # Проверяем настройки YandexGPT
    api_key = os.getenv("YANDEX_GPT_API_KEY")
    folder_id = os.getenv("YANDEX_GPT_FOLDER_ID")
    
    if not api_key or not folder_id:
        print("[WARN] YANDEX_GPT_API_KEY или YANDEX_GPT_FOLDER_ID не настроены")
        print("[WARN] Будет использован fallback на универсальный сервис")
    
    # Проверяем подключение к Qdrant
    searcher = YandexGPTProductSearch("http://localhost:6333")
    if not searcher.test_connection():
        print("[ERROR] Не удалось подключиться к Qdrant")
        return
    
    # Инициализируем пакетный поиск
    batch_search = YandexGPTBatchSearch("http://localhost:6333")
    
    # Загружаем запросы из файла
    queries_file = "scripts/sample_queries.json"
    queries = batch_search.load_queries_from_file(queries_file)
    
    if not queries:
        print("[ERROR] Не удалось загрузить запросы из файла")
        return
    
    print(f"[INFO] Загружено {len(queries)} запросов из {queries_file}")
    print(f"[INFO] Qdrant URL: http://localhost:6333")
    print(f"[INFO] Коллекция: product_embeddings_yandex")
    print(f"[INFO] Метод эмбеддингов: YandexGPT Embeddings")
    print("-" * 60)
    
    # Выполняем пакетный поиск
    results = await batch_search.run_batch_search(queries)
    
    # Сохраняем результаты в файл
    output_file = batch_search.save_results_to_file(results, "yandex_batch_search_results")
    
    if output_file:
        print(f"\n[SUCCESS] Результаты сохранены в файл: {output_file}")
        
        # Выводим краткую статистику
        successful_queries = sum(1 for r in results if 'error' not in r)
        total_found = sum(r['results_count'] for r in results if 'error' not in r)
        
        print(f"[STATS] Успешных запросов: {successful_queries}/{len(results)}")
        print(f"[STATS] Всего найдено товаров: {total_found}")
        print(f"[STATS] Среднее на запрос: {total_found / max(successful_queries, 1):.2f}")
    else:
        print("[ERROR] Не удалось сохранить результаты")

if __name__ == "__main__":
    asyncio.run(main())
