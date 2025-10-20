#!/usr/bin/env python3
"""
Простой HTTP сервер для эмуляции Qdrant API
Использование: python simple_qdrant_server.py [--port 6333]
"""

import json
import argparse
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import uuid
from typing import Dict, List, Any
import threading
import time

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Глобальные переменные для хранения данных
collections = {}
points = {}

class SimpleQdrantHandler(BaseHTTPRequestHandler):
    """Обработчик HTTP запросов для эмуляции Qdrant API"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """Обработка GET запросов"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        if path == '/collections':
            self.handle_get_collections()
        elif path.startswith('/collections/') and len(path.split('/')) == 3:
            collection_name = path.split('/')[-1]
            self.handle_get_collection(collection_name)
        elif path == '/health':
            self.handle_health()
        else:
            self.send_error(404, "Not Found")
    
    def do_PUT(self):
        """Обработка PUT запросов"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        logger.info(f"🔧 PUT запрос: {path}")
        
        if path.startswith('/collections/') and '/points' in path:
            collection_name = path.split('/')[2]
            logger.info(f"📝 Вставка точек в коллекцию: {collection_name}")
            self.handle_insert_points(collection_name)
        elif path.startswith('/collections/'):
            collection_name = path.split('/')[-1]
            logger.info(f"📝 Создание коллекции: {collection_name}")
            self.handle_create_collection(collection_name)
        else:
            logger.warning(f"❌ Неизвестный PUT путь: {path}")
            self.send_error(404, "Not Found")
    
    def do_POST(self):
        """Обработка POST запросов"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        if path.startswith('/collections/') and '/points/search' in path:
            collection_name = path.split('/')[2]
            self.handle_search_points(collection_name)
        else:
            self.send_error(404, "Not Found")
    
    def handle_health(self):
        """Обработка запроса здоровья"""
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        response = {"status": "ok"}
        self.wfile.write(json.dumps(response).encode())
    
    def handle_get_collections(self):
        """Получить список коллекций"""
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        
        collections_list = []
        for name, config in collections.items():
            collections_list.append({
                "name": name,
                "vectors": config.get("vectors", {}),
                "points_count": len(points.get(name, {}))
            })
        
        response = {"collections": collections_list}
        self.wfile.write(json.dumps(response).encode())
    
    def handle_get_collection(self, collection_name):
        """Получить информацию о коллекции"""
        if collection_name not in collections:
            self.send_error(404, "Collection not found")
            return
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        
        config = collections[collection_name]
        response = {
            "name": collection_name,
            "vectors": config.get("vectors", {}),
            "points_count": len(points.get(collection_name, {})),
            "status": "green"
        }
        self.wfile.write(json.dumps(response).encode())
    
    def handle_create_collection(self, collection_name):
        """Создать коллекцию"""
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        
        try:
            config = json.loads(post_data.decode('utf-8'))
            
            if collection_name in collections:
                self.send_response(409)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                response = {"status": {"error": "Collection already exists"}}
                self.wfile.write(json.dumps(response).encode())
                return
            
            collections[collection_name] = config
            points[collection_name] = {}
            
            logger.info(f"✅ Коллекция '{collection_name}' создана")
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            response = {"status": "ok"}
            self.wfile.write(json.dumps(response).encode())
            
        except Exception as e:
            self.send_error(400, f"Invalid JSON: {str(e)}")
    
    def handle_insert_points(self, collection_name):
        """Вставить точки в коллекцию"""
        if collection_name not in collections:
            self.send_error(404, "Collection not found")
            return
        
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        
        try:
            data = json.loads(post_data.decode('utf-8'))
            points_data = data.get('points', [])
            
            inserted_count = 0
            for point in points_data:
                point_id = point.get('id')
                
                # Конвертируем строковые ID в числовые
                if isinstance(point_id, str):
                    try:
                        # Пытаемся извлечь число из строки
                        numeric_id = int(''.join(filter(str.isdigit, point_id)))
                        point['id'] = numeric_id
                    except ValueError:
                        # Если не получается, генерируем случайный ID
                        point['id'] = abs(hash(point_id)) % 1000000
                
                points[collection_name][point['id']] = point
                inserted_count += 1
            
            logger.info(f"✅ Вставлено {inserted_count} точек в коллекцию '{collection_name}'")
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            response = {"status": "ok"}
            self.wfile.write(json.dumps(response).encode())
            
        except Exception as e:
            logger.error(f"❌ Ошибка вставки точек: {e}")
            self.send_error(400, f"Invalid data: {str(e)}")
    
    def handle_search_points(self, collection_name):
        """Поиск похожих точек"""
        if collection_name not in collections:
            self.send_error(404, "Collection not found")
            return
        
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        
        try:
            data = json.loads(post_data.decode('utf-8'))
            query_vector = data.get('vector', [])
            limit = data.get('limit', 10)
            
            # Простой поиск по косинусному сходству
            results = []
            collection_points = points.get(collection_name, {})
            
            for point_id, point in collection_points.items():
                vector = point.get('vector', [])
                if len(vector) == len(query_vector):
                    # Вычисляем простое сходство
                    similarity = self.calculate_similarity(query_vector, vector)
                    results.append({
                        "id": point_id,
                        "score": similarity,
                        "payload": point.get('payload', {})
                    })
            
            # Сортируем по убыванию сходства
            results.sort(key=lambda x: x['score'], reverse=True)
            results = results[:limit]
            
            logger.info(f"🔍 Найдено {len(results)} похожих точек")
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(results).encode())
            
        except Exception as e:
            logger.error(f"❌ Ошибка поиска: {e}")
            self.send_error(400, f"Search error: {str(e)}")
    
    def calculate_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Вычисляет простое косинусное сходство"""
        try:
            import math
            
            dot_product = sum(a * b for a, b in zip(vec1, vec2))
            norm1 = math.sqrt(sum(a * a for a in vec1))
            norm2 = math.sqrt(sum(b * b for b in vec2))
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            return dot_product / (norm1 * norm2)
        except:
            return 0.0
    
    def log_message(self, format, *args):
        """Отключаем стандартное логирование HTTP сервера"""
        pass

def run_server(port: int = 6333):
    """Запустить сервер"""
    server_address = ('', port)
    httpd = HTTPServer(server_address, SimpleQdrantHandler)
    
    logger.info(f"🚀 Простой Qdrant сервер запущен на порту {port}")
    logger.info(f"📡 API доступен по адресу: http://localhost:{port}")
    logger.info("🛑 Для остановки нажмите Ctrl+C")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        logger.info("🛑 Сервер остановлен")
        httpd.shutdown()

def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Простой Qdrant сервер')
    parser.add_argument('--port', type=int, default=6333, help='Порт для запуска сервера')
    
    args = parser.parse_args()
    
    run_server(args.port)

if __name__ == "__main__":
    main()
