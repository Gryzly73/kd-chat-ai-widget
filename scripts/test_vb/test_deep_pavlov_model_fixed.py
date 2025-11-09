#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Тестирование модели DeepPavlov/rubert-base-cased-sentence
Специализированная модель для русского языка
"""

import os
import sys
import json
import time
import logging
from datetime import datetime
from typing import List, Dict, Any, Tuple
import numpy as np
from sentence_transformers import SentenceTransformer
import requests

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class DeepPavlovEmbeddingService:
    """Сервис для генерации эмбеддингов с помощью DeepPavlov модели"""
    
    def __init__(self):
        self.model = None
        self.model_name = "DeepPavlov/rubert-base-cased-sentence"
        self.vector_size = None
        self.load_model()
    
    def load_model(self):
        """Загрузка модели DeepPavlov"""
        try:
            logger.info(f"[INFO] Загружаем специализированную модель: {self.model_name}")
            self.model = SentenceTransformer(self.model_name)
            self.vector_size = self.model.get_sentence_embedding_dimension()
            logger.info(f"[SUCCESS] Модель загружена: {self.model_name} (размер вектора: {self.vector_size})")
        except Exception as e:
            logger.error(f"[ERROR] Ошибка загрузки модели: {e}")
            self.model = None
            self.vector_size = 768  # Стандартный размер для rubert-base
    
    def generate_embedding(self, text: str) -> List[float]:
        """Генерация эмбеддинга для текста"""
        if not self.model:
            logger.error("[ERROR] Модель не загружена")
            return []
        
        try:
            embedding = self.model.encode(text, normalize_embeddings=True)
            logger.info(f"[SUCCESS] Эмбеддинг сгенерирован (размер: {len(embedding)})")
            return embedding.tolist()
        except Exception as e:
            logger.error(f"[ERROR] Ошибка генерации эмбеддинга: {e}")
            return []

class DeepPavlovTester:
    """Тестер для модели DeepPavlov"""
    
    def __init__(self):
        self.embedding_service = DeepPavlovEmbeddingService()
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
    
    def test_model_loading(self):
        """Тест загрузки модели"""
        print("ТЕСТИРОВАНИЕ ЗАГРУЗКИ МОДЕЛИ")
        print("=" * 50)
        
        if self.embedding_service.model:
            print(f"[SUCCESS] Модель загружена: {self.embedding_service.model_name}")
            print(f"   Размер вектора: {self.embedding_service.vector_size}")
            return True
        else:
            print(f"[ERROR] Модель не загружена: {self.embedding_service.model_name}")
            return False
    
    def test_embedding_generation(self):
        """Тест генерации эмбеддингов"""
        print("\nТЕСТИРОВАНИЕ ГЕНЕРАЦИИ ЭМБЕДДИНГОВ")
        print("=" * 50)
        
        results = []
        total_time = 0
        
        for phrase in self.test_phrases[:5]:  # Тестируем первые 5 фраз
            print(f"\nФраза: '{phrase}'")
            
            start_time = time.time()
            embedding = self.embedding_service.generate_embedding(phrase)
            end_time = time.time()
            
            generation_time = end_time - start_time
            total_time += generation_time
            
            if embedding:
                print(f"   [SUCCESS] Эмбеддинг сгенерирован (время: {generation_time:.3f}s, размер: {len(embedding)})")
                results.append({
                    "phrase": phrase,
                    "embedding_size": len(embedding),
                    "generation_time": generation_time,
                    "success": True
                })
            else:
                print(f"   [ERROR] Ошибка генерации эмбеддинга")
                results.append({
                    "phrase": phrase,
                    "success": False
                })
        
        print(f"\nСтатистика генерации:")
        print(f"   Время обработки {len(results)} фраз: {total_time:.3f}s")
        print(f"   Среднее время на фразу: {total_time/len(results):.3f}s")
        
        return results
    
    def test_semantic_similarity(self):
        """Тест семантического сходства"""
        print("\nТЕСТИРОВАНИЕ СЕМАНТИЧЕСКОГО СХОДСТВА")
        print("=" * 50)
        
        results = []
        
        for query, target in self.test_queries:
            print(f"\nЗапрос: '{query}' -> Цель: '{target}'")
            
            # Генерируем эмбеддинги
            query_embedding = self.embedding_service.generate_embedding(query)
            target_embedding = self.embedding_service.generate_embedding(target)
            
            if query_embedding and target_embedding:
                # Вычисляем косинусное сходство
                similarity = np.dot(query_embedding, target_embedding) / (
                    np.linalg.norm(query_embedding) * np.linalg.norm(target_embedding)
                )
                
                print(f"   Сходство: {similarity:.4f}")
                
                # Оценка качества
                if similarity > 0.8:
                    quality = "отличное"
                elif similarity > 0.6:
                    quality = "хорошее"
                elif similarity > 0.4:
                    quality = "среднее"
                else:
                    quality = "низкое"
                
                print(f"   Качество: {quality}")
                
                results.append({
                    "query": query,
                    "target": target,
                    "similarity": float(similarity),
                    "quality": quality
                })
            else:
                print(f"   [ERROR] Ошибка генерации эмбеддингов")
                results.append({
                    "query": query,
                    "target": target,
                    "similarity": 0.0,
                    "quality": "ошибка"
                })
        
        return results
    
    def test_performance(self):
        """Тест производительности"""
        print("\nТЕСТИРОВАНИЕ ПРОИЗВОДИТЕЛЬНОСТИ")
        print("=" * 50)
        
        test_phrases = self.test_phrases[:5]
        total_time = 0
        successful_generations = 0
        
        for phrase in test_phrases:
            start_time = time.time()
            embedding = self.embedding_service.generate_embedding(phrase)
            end_time = time.time()
            
            generation_time = end_time - start_time
            total_time += generation_time
            
            if embedding:
                successful_generations += 1
        
        print(f"Результаты производительности:")
        print(f"   Обработано фраз: {len(test_phrases)}")
        print(f"   Успешных генераций: {successful_generations}")
        print(f"   Общее время: {total_time:.3f}s")
        print(f"   Среднее время на фразу: {total_time/len(test_phrases):.3f}s")
        print(f"   Скорость: {len(test_phrases)/total_time:.1f} фраз/сек")
        
        return {
            "total_phrases": len(test_phrases),
            "successful_generations": successful_generations,
            "total_time": total_time,
            "avg_time_per_phrase": total_time/len(test_phrases),
            "phrases_per_second": len(test_phrases)/total_time
        }
    
    def generate_report(self, embedding_results, similarity_results, performance_results):
        """Генерация отчета"""
        print("\nОТЧЕТ ТЕСТИРОВАНИЯ DEEPPAVLOV МОДЕЛИ")
        print("=" * 60)
        
        # Статистика генерации
        successful_embeddings = sum(1 for r in embedding_results if r.get("success", False))
        avg_generation_time = sum(r.get("generation_time", 0) for r in embedding_results if r.get("success", False)) / max(successful_embeddings, 1)
        
        print(f"Статистика генерации эмбеддингов:")
        print(f"   Успешных генераций: {successful_embeddings}/{len(embedding_results)}")
        print(f"   Среднее время генерации: {avg_generation_time:.3f}s")
        print(f"   Размер вектора: {self.embedding_service.vector_size}")
        
        # Статистика сходства
        similarities = [r["similarity"] for r in similarity_results if r["similarity"] > 0]
        avg_similarity = sum(similarities) / len(similarities) if similarities else 0
        
        quality_counts = {}
        for r in similarity_results:
            quality = r["quality"]
            quality_counts[quality] = quality_counts.get(quality, 0) + 1
        
        print(f"\nСтатистика семантического сходства:")
        print(f"   Среднее сходство: {avg_similarity:.4f}")
        print(f"   Распределение качества:")
        for quality, count in quality_counts.items():
            print(f"     {quality}: {count}")
        
        # Статистика производительности
        print(f"\nСтатистика производительности:")
        print(f"   Скорость обработки: {performance_results['phrases_per_second']:.1f} фраз/сек")
        print(f"   Среднее время на фразу: {performance_results['avg_time_per_phrase']:.3f}s")
        
        # Рекомендации
        print(f"\nРЕКОМЕНДАЦИИ:")
        if avg_similarity > 0.7:
            print(f"   [SUCCESS] Отличное качество семантического поиска")
        elif avg_similarity > 0.5:
            print(f"   [SUCCESS] Хорошее качество семантического поиска")
        else:
            print(f"   [WARNING] Качество семантического поиска требует улучшения")
        
        if performance_results['phrases_per_second'] > 10:
            print(f"   [SUCCESS] Высокая скорость обработки")
        elif performance_results['phrases_per_second'] > 5:
            print(f"   [SUCCESS] Приемлемая скорость обработки")
        else:
            print(f"   [WARNING] Низкая скорость обработки")
        
        # Сохранение отчета
        report = {
            "model_name": self.embedding_service.model_name,
            "test_timestamp": datetime.now().isoformat(),
            "embedding_results": embedding_results,
            "similarity_results": similarity_results,
            "performance_results": performance_results,
            "summary": {
                "avg_similarity": avg_similarity,
                "avg_generation_time": avg_generation_time,
                "phrases_per_second": performance_results['phrases_per_second'],
                "vector_size": self.embedding_service.vector_size
            }
        }
        
        report_filename = f"deep_pavlov_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_filename, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        print(f"\nОтчет сохранен в файл: {report_filename}")
        
        return report

def main():
    """Основная функция тестирования"""
    print("ТЕСТИРОВАНИЕ МОДЕЛИ DEEPPAVLOV/RUBERT-BASE-CASED-SENTENCE")
    print("=" * 70)
    print("Специализированная модель для русского языка")
    print("=" * 70)
    
    tester = DeepPavlovTester()
    
    # Тест загрузки модели
    if not tester.test_model_loading():
        print("[ERROR] Не удалось загрузить модель. Завершение тестирования.")
        return
    
    # Тест генерации эмбеддингов
    embedding_results = tester.test_embedding_generation()
    
    # Тест семантического сходства
    similarity_results = tester.test_semantic_similarity()
    
    # Тест производительности
    performance_results = tester.test_performance()
    
    # Генерация отчета
    report = tester.generate_report(embedding_results, similarity_results, performance_results)
    
    print("\n[SUCCESS] Тестирование завершено!")
    print(f"Модель: {tester.embedding_service.model_name}")
    print(f"Размер вектора: {tester.embedding_service.vector_size}")
    print(f"Среднее сходство: {report['summary']['avg_similarity']:.4f}")
    print(f"Скорость: {report['summary']['phrases_per_second']:.1f} фраз/сек")

if __name__ == "__main__":
    main()
