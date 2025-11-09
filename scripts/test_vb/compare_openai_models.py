#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Улучшенное тестирование OpenAI Embeddings с поддержкой новых моделей
"""

import os
import sys
import json
import time
import logging
from datetime import datetime
from typing import List, Dict, Any, Tuple
import numpy as np
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ImprovedOpenAIEmbeddingService:
    """Улучшенный сервис для генерации эмбеддингов с поддержкой новых моделей"""
    
    def __init__(self, model_name: str = "text-embedding-3-small"):
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.model_name = model_name
        self.vector_size = self._get_vector_size(model_name)
        self.load_model()
    
    def _get_vector_size(self, model_name: str) -> int:
        """Получение размера вектора для модели"""
        vector_sizes = {
            "text-embedding-ada-002": 1536,
            "text-embedding-3-small": 1536,
            "text-embedding-3-large": 3072
        }
        return vector_sizes.get(model_name, 1536)
    
    def load_model(self):
        """Настройка OpenAI API"""
        try:
            if not self.api_key:
                logger.error("[ERROR] OPENAI_API_KEY не найден в переменных окружения")
                self.api_key = None
                return
            
            # Проверяем доступность API
            from openai import OpenAI
            client = OpenAI(api_key=self.api_key)
            logger.info(f"[SUCCESS] OpenAI API настроен: {self.model_name} (размер вектора: {self.vector_size})")
        except Exception as e:
            logger.error(f"[ERROR] Ошибка настройки OpenAI API: {e}")
            self.api_key = None
    
    def generate_embedding(self, text: str) -> List[float]:
        """Генерация эмбеддинга для текста"""
        if not self.api_key:
            logger.error("[ERROR] OpenAI API не настроен")
            return []
        
        try:
            from openai import OpenAI
            client = OpenAI(api_key=self.api_key)
            
            response = client.embeddings.create(
                input=text,
                model=self.model_name
            )
            
            embedding = response.data[0].embedding
            logger.info(f"[SUCCESS] OpenAI эмбеддинг сгенерирован (размер: {len(embedding)})")
            return embedding
        except Exception as e:
            logger.error(f"[ERROR] Ошибка генерации OpenAI эмбеддинга: {e}")
            return []

class ModelComparisonTester:
    """Тестер для сравнения разных моделей OpenAI"""
    
    def __init__(self):
        self.test_phrases = [
            "Привет, как дела?",
            "Кот спит на диване", 
            "Сегодня хорошая погода",
            "Машина едет по дороге",
            "Солнце светит ярко",
            "Собака играет во дворе",
            "Дождь идет уже час",
            "Книга лежит на столе",
            "Музыка играет громко",
            "Цветы растут в саду"
        ]
        
        self.test_queries = [
            ("кот", "Кот спит на диване"),
            ("привет", "Привет, как дела?"),
            ("погода", "Сегодня хорошая погода"),
            ("машина", "Машина едет по дороге"),
            ("солнце", "Солнце светит ярко"),
            ("собака", "Собака играет во дворе"),
            ("дождь", "Дождь идет уже час"),
            ("книга", "Книга лежит на столе"),
            ("музыка", "Музыка играет громко"),
            ("цветы", "Цветы растут в саду")
        ]
        
        self.models_to_test = [
            "text-embedding-ada-002",
            "text-embedding-3-small", 
            "text-embedding-3-large"
        ]
    
    def test_model(self, model_name: str) -> Dict:
        """Тестирование конкретной модели"""
        print(f"\nТЕСТИРОВАНИЕ МОДЕЛИ: {model_name}")
        print("=" * 60)
        
        service = ImprovedOpenAIEmbeddingService(model_name)
        
        if not service.api_key:
            print(f"[ERROR] Не удалось настроить {model_name}")
            return {"model": model_name, "success": False}
        
        # Тест генерации эмбеддингов
        embedding_results = []
        total_time = 0
        
        for phrase in self.test_phrases[:5]:  # Тестируем первые 5 фраз
            start_time = time.time()
            embedding = service.generate_embedding(phrase)
            end_time = time.time()
            
            generation_time = end_time - start_time
            total_time += generation_time
            
            if embedding:
                embedding_results.append({
                    "phrase": phrase,
                    "embedding_size": len(embedding),
                    "generation_time": generation_time,
                    "success": True
                })
            else:
                embedding_results.append({
                    "phrase": phrase,
                    "success": False
                })
        
        # Тест семантического сходства
        similarity_results = []
        
        for query, target in self.test_queries:
            query_embedding = service.generate_embedding(query)
            target_embedding = service.generate_embedding(target)
            
            if query_embedding and target_embedding:
                # Вычисляем косинусное сходство
                similarity = np.dot(query_embedding, target_embedding) / (
                    np.linalg.norm(query_embedding) * np.linalg.norm(target_embedding)
                )
                
                # Оценка качества
                if similarity > 0.8:
                    quality = "отличное"
                elif similarity > 0.6:
                    quality = "хорошее"
                elif similarity > 0.4:
                    quality = "среднее"
                else:
                    quality = "низкое"
                
                similarity_results.append({
                    "query": query,
                    "target": target,
                    "similarity": float(similarity),
                    "quality": quality
                })
        
        # Статистика
        successful_embeddings = sum(1 for r in embedding_results if r.get("success", False))
        avg_generation_time = sum(r.get("generation_time", 0) for r in embedding_results if r.get("success", False)) / max(successful_embeddings, 1)
        
        similarities = [r["similarity"] for r in similarity_results if r["similarity"] > 0]
        avg_similarity = sum(similarities) / len(similarities) if similarities else 0
        
        quality_counts = {}
        for r in similarity_results:
            quality = r["quality"]
            quality_counts[quality] = quality_counts.get(quality, 0) + 1
        
        result = {
            "model": model_name,
            "vector_size": service.vector_size,
            "success": True,
            "embedding_results": embedding_results,
            "similarity_results": similarity_results,
            "stats": {
                "successful_embeddings": successful_embeddings,
                "total_embeddings": len(embedding_results),
                "avg_generation_time": avg_generation_time,
                "total_time": total_time,
                "avg_similarity": avg_similarity,
                "quality_distribution": quality_counts
            }
        }
        
        # Вывод результатов
        print(f"Размер вектора: {service.vector_size}")
        print(f"Успешных генераций: {successful_embeddings}/{len(embedding_results)}")
        print(f"Среднее время генерации: {avg_generation_time:.3f}s")
        print(f"Среднее сходство: {avg_similarity:.4f}")
        print(f"Распределение качества:")
        for quality, count in quality_counts.items():
            print(f"  {quality}: {count}")
        
        return result
    
    def compare_models(self) -> Dict:
        """Сравнение всех моделей"""
        print("СРАВНЕНИЕ МОДЕЛЕЙ OPENAI EMBEDDINGS")
        print("=" * 70)
        
        results = {}
        
        for model_name in self.models_to_test:
            try:
                result = self.test_model(model_name)
                results[model_name] = result
            except Exception as e:
                print(f"[ERROR] Ошибка тестирования {model_name}: {e}")
                results[model_name] = {"model": model_name, "success": False, "error": str(e)}
        
        # Сравнительный анализ
        print("\nСРАВНИТЕЛЬНЫЙ АНАЛИЗ")
        print("=" * 50)
        
        successful_models = {k: v for k, v in results.items() if v.get("success", False)}
        
        if successful_models:
            print(f"{'Модель':<30} {'Размер':<8} {'Сходство':<10} {'Время':<8} {'Качество'}")
            print("-" * 70)
            
            for model_name, result in successful_models.items():
                stats = result["stats"]
                vector_size = result["vector_size"]
                avg_similarity = stats["avg_similarity"]
                avg_time = stats["avg_generation_time"]
                
                # Определяем общее качество
                if avg_similarity > 0.8:
                    overall_quality = "Отличное"
                elif avg_similarity > 0.6:
                    overall_quality = "Хорошее"
                elif avg_similarity > 0.4:
                    overall_quality = "Среднее"
                else:
                    overall_quality = "Низкое"
                
                print(f"{model_name:<30} {vector_size:<8} {avg_similarity:.4f}     {avg_time:.3f}s   {overall_quality}")
            
            # Рекомендации
            print("\nРЕКОМЕНДАЦИИ:")
            
            # Лучшее качество
            best_quality = max(successful_models.items(), key=lambda x: x[1]["stats"]["avg_similarity"])
            print(f"🏆 Лучшее качество: {best_quality[0]} (сходство: {best_quality[1]['stats']['avg_similarity']:.4f})")
            
            # Лучшая скорость
            fastest = min(successful_models.items(), key=lambda x: x[1]["stats"]["avg_generation_time"])
            print(f"⚡ Лучшая скорость: {fastest[0]} (время: {fastest[1]['stats']['avg_generation_time']:.3f}s)")
            
            # Лучшее соотношение цена/качество
            small_model = successful_models.get("text-embedding-3-small")
            if small_model:
                print(f"💰 Лучшее соотношение цена/качество: text-embedding-3-small")
            
            # Для максимального качества
            large_model = successful_models.get("text-embedding-3-large")
            if large_model:
                print(f"🎯 Для максимального качества: text-embedding-3-large")
        
        # Сохранение отчета
        report = {
            "comparison_timestamp": datetime.now().isoformat(),
            "models_tested": list(results.keys()),
            "results": results,
            "summary": {
                "successful_models": len(successful_models),
                "total_models": len(self.models_to_test)
            }
        }
        
        report_filename = f"openai_models_comparison_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_filename, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        print(f"\nОтчет сохранен в файл: {report_filename}")
        
        return report

def main():
    """Основная функция"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Сравнение моделей OpenAI Embeddings")
    parser.add_argument("--model", help="Тестировать конкретную модель")
    parser.add_argument("--compare", action="store_true", help="Сравнить все модели")
    
    args = parser.parse_args()
    
    tester = ModelComparisonTester()
    
    if args.model:
        # Тестирование конкретной модели
        result = tester.test_model(args.model)
        if result.get("success"):
            print(f"\n[SUCCESS] Тестирование {args.model} завершено!")
        else:
            print(f"\n[ERROR] Тестирование {args.model} не удалось!")
    else:
        # Сравнение всех моделей
        report = tester.compare_models()
        print(f"\n[SUCCESS] Сравнение завершено!")
        print(f"Протестировано моделей: {report['summary']['successful_models']}/{report['summary']['total_models']}")

if __name__ == "__main__":
    main()
