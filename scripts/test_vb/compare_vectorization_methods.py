#!/usr/bin/env python3
"""
Сравнительный тест разных методов векторизации
Сравнивает базовые и улучшенные подходы
"""

import os
import sys
import json
import logging
import time
from datetime import datetime
from typing import List, Dict, Any, Optional

# Добавляем путь к скриптам
sys.path.insert(0, os.path.dirname(__file__))

from generate_test_vectors import RussianSentenceTransformer as BasicTransformer
from generate_improved_test_vectors import ImprovedRussianSentenceTransformer as ImprovedTransformer

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('comparison_test.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class VectorizationComparison:
    """Сравнение разных методов векторизации"""
    
    def __init__(self):
        self.basic_transformer = BasicTransformer()
        self.improved_transformer = ImprovedTransformer()
        
        # Тестовые фразы для сравнения
        self.test_phrases = [
            "Привет, как дела?",
            "Кот спит на диване",
            "Сегодня хорошая погода",
            "Машина едет по дороге",
            "Солнце светит ярко"
        ]
        
        # Тестовые запросы для поиска
        self.test_queries = [
            "привет",
            "кот",
            "погода",
            "автомобиль",
            "солнце"
        ]
        
        self.results = {
            'basic_model': None,
            'improved_model': None,
            'comparison_results': []
        }
    
    def test_model_loading(self):
        """Тестирование загрузки моделей"""
        print("🔄 ТЕСТИРОВАНИЕ ЗАГРУЗКИ МОДЕЛЕЙ")
        print("=" * 50)
        
        # Базовая модель
        if self.basic_transformer.model:
            print(f"✅ Базовая модель: {self.basic_transformer.model_name}")
            print(f"   Размер вектора: {self.basic_transformer.get_vector_size()}")
        else:
            print("❌ Базовая модель не загружена")
        
        # Улучшенная модель
        if self.improved_transformer.model:
            print(f"✅ Улучшенная модель: {self.improved_transformer.model_name}")
            print(f"   Размер вектора: {self.improved_transformer.vector_size}")
        else:
            print("❌ Улучшенная модель не загружена")
        
        print()
    
    def test_embedding_generation(self):
        """Тестирование генерации эмбеддингов"""
        print("🧠 ТЕСТИРОВАНИЕ ГЕНЕРАЦИИ ЭМБЕДДИНГОВ")
        print("=" * 50)
        
        for phrase in self.test_phrases:
            print(f"\nФраза: '{phrase}'")
            
            # Базовая модель
            if self.basic_transformer.model:
                start_time = time.time()
                basic_embedding = self.basic_transformer.generate_embedding(phrase)
                basic_time = time.time() - start_time
                
                if basic_embedding:
                    print(f"   Базовая модель: ✅ (время: {basic_time:.3f}s, размер: {len(basic_embedding)})")
                else:
                    print(f"   Базовая модель: ❌")
            else:
                print(f"   Базовая модель: ❌ (не загружена)")
            
            # Улучшенная модель
            if self.improved_transformer.model:
                start_time = time.time()
                improved_embedding = self.improved_transformer.generate_embedding(phrase)
                improved_time = time.time() - start_time
                
                if improved_embedding:
                    print(f"   Улучшенная модель: ✅ (время: {improved_time:.3f}s, размер: {len(improved_embedding)})")
                else:
                    print(f"   Улучшенная модель: ❌")
            else:
                print(f"   Улучшенная модель: ❌ (не загружена)")
        
        print()
    
    def test_semantic_similarity(self):
        """Тестирование семантического сходства"""
        print("🔍 ТЕСТИРОВАНИЕ СЕМАНТИЧЕСКОГО СХОДСТВА")
        print("=" * 50)
        
        # Тестовые пары для сравнения семантического сходства
        test_pairs = [
            ("кот", "Кот спит на диване"),
            ("привет", "Привет, как дела?"),
            ("погода", "Сегодня хорошая погода"),
            ("машина", "Машина едет по дороге"),
            ("солнце", "Солнце светит ярко")
        ]
        
        for query, target_phrase in test_pairs:
            print(f"\nЗапрос: '{query}' → Цель: '{target_phrase}'")
            
            # Базовая модель
            if self.basic_transformer.model:
                query_embedding = self.basic_transformer.generate_embedding(query)
                target_embedding = self.basic_transformer.generate_embedding(target_phrase)
                
                if query_embedding and target_embedding:
                    similarity = self._calculate_cosine_similarity(query_embedding, target_embedding)
                    print(f"   Базовая модель: {similarity:.4f}")
                else:
                    print(f"   Базовая модель: ❌")
            else:
                print(f"   Базовая модель: ❌ (не загружена)")
            
            # Улучшенная модель
            if self.improved_transformer.model:
                query_embedding = self.improved_transformer.generate_embedding(query)
                target_embedding = self.improved_transformer.generate_embedding(target_phrase)
                
                if query_embedding and target_embedding:
                    similarity = self._calculate_cosine_similarity(query_embedding, target_embedding)
                    print(f"   Улучшенная модель: {similarity:.4f}")
                else:
                    print(f"   Улучшенная модель: ❌")
            else:
                print(f"   Улучшенная модель: ❌ (не загружена)")
        
        print()
    
    def _calculate_cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Вычислить косинусное сходство между векторами"""
        import numpy as np
        
        vec1 = np.array(vec1)
        vec2 = np.array(vec2)
        
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def test_performance(self):
        """Тестирование производительности"""
        print("⚡ ТЕСТИРОВАНИЕ ПРОИЗВОДИТЕЛЬНОСТИ")
        print("=" * 50)
        
        # Тест производительности базовой модели
        if self.basic_transformer.model:
            print("\nБазовая модель:")
            start_time = time.time()
            
            for phrase in self.test_phrases:
                self.basic_transformer.generate_embedding(phrase)
            
            basic_total_time = time.time() - start_time
            print(f"   Время обработки {len(self.test_phrases)} фраз: {basic_total_time:.3f}s")
            print(f"   Среднее время на фразу: {basic_total_time/len(self.test_phrases):.3f}s")
        
        # Тест производительности улучшенной модели
        if self.improved_transformer.model:
            print("\nУлучшенная модель:")
            start_time = time.time()
            
            for phrase in self.test_phrases:
                self.improved_transformer.generate_embedding(phrase)
            
            improved_total_time = time.time() - start_time
            print(f"   Время обработки {len(self.test_phrases)} фраз: {improved_total_time:.3f}s")
            print(f"   Среднее время на фразу: {improved_total_time/len(self.test_phrases):.3f}s")
        
        print()
    
    def generate_comparison_report(self):
        """Генерировать отчет сравнения"""
        print("📊 ОТЧЕТ СРАВНЕНИЯ МОДЕЛЕЙ")
        print("=" * 50)
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'basic_model': {
                'name': self.basic_transformer.model_name if self.basic_transformer.model else None,
                'vector_size': self.basic_transformer.get_vector_size() if self.basic_transformer.model else 0,
                'loaded': self.basic_transformer.model is not None
            },
            'improved_model': {
                'name': self.improved_transformer.model_name if self.improved_transformer.model else None,
                'vector_size': self.improved_transformer.vector_size if self.improved_transformer.model else 0,
                'loaded': self.improved_transformer.model is not None
            },
            'recommendations': []
        }
        
        # Рекомендации
        if self.basic_transformer.model and self.improved_transformer.model:
            if self.improved_transformer.vector_size > self.basic_transformer.get_vector_size():
                report['recommendations'].append("Улучшенная модель имеет больший размер вектора - лучше для качества")
            
            if self.improved_transformer.model_name != self.basic_transformer.model_name:
                report['recommendations'].append(f"Используются разные модели: {self.basic_transformer.model_name} vs {self.improved_transformer.model_name}")
        
        if not self.basic_transformer.model:
            report['recommendations'].append("Базовая модель не загружена - проверьте установку sentence-transformers")
        
        if not self.improved_transformer.model:
            report['recommendations'].append("Улучшенная модель не загружена - попробуйте установить дополнительные модели")
        
        # Сохраняем отчет
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"comparison_report_{timestamp}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2, default=str)
        
        print(f"📄 Отчет сохранен в файл: {filename}")
        
        # Выводим рекомендации
        if report['recommendations']:
            print("\n💡 РЕКОМЕНДАЦИИ:")
            for i, rec in enumerate(report['recommendations'], 1):
                print(f"   {i}. {rec}")
        
        print()
    
    def run_full_comparison(self):
        """Запустить полное сравнение"""
        print("🧪 ПОЛНОЕ СРАВНЕНИЕ МОДЕЛЕЙ ВЕКТОРИЗАЦИИ")
        print("=" * 60)
        
        self.test_model_loading()
        self.test_embedding_generation()
        self.test_semantic_similarity()
        self.test_performance()
        self.generate_comparison_report()
        
        print("✅ Сравнение завершено!")

def main():
    """Главная функция"""
    comparison = VectorizationComparison()
    comparison.run_full_comparison()

if __name__ == "__main__":
    main()
