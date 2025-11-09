import os
import socket
import sys
import csv
import json
import time
import logging
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime

from dotenv import load_dotenv

# Ensure imports work when running as a script
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.append(CURRENT_DIR)
# Also add parent 'scripts' directory for shared modules
PARENT_DIR = os.path.dirname(CURRENT_DIR)
if PARENT_DIR not in sys.path:
    sys.path.append(PARENT_DIR)
# Загружаем переменные окружения как в рабочем скрипте (без жёсткого пути)
load_dotenv()

from scripts.core.universal_embedding_service import UniversalEmbeddingService, EmbeddingMethod

import requests
import pymysql
from pymysql.cursors import DictCursor


logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(name)s - %(message)s")
logger = logging.getLogger("gen_name_category_features")


COLLECTION_NAME = "product_embeddings_name_category_features"


class SimpleQdrantClient:
    """Простой HTTP‑клиент Qdrant по аналогии с generate_embeddings_name_category.py"""

    def __init__(self, url: str):
        self.url = url.rstrip('/')
        self.collection_name = COLLECTION_NAME

    def test_connection(self) -> bool:
        try:
            resp = requests.get(f"{self.url}/collections", timeout=5)
            return resp.status_code == 200
        except Exception:
            return False

    def create_collection(self, vector_size: int) -> bool:
        try:
            try:
                requests.delete(f"{self.url}/collections/{self.collection_name}", timeout=5)
                logging.info(f"[COLLECTION] Удалена существующая {self.collection_name}")
            except Exception:
                pass
            cfg = {"vectors": {"size": vector_size, "distance": "Cosine"}}
            resp = requests.put(f"{self.url}/collections/{self.collection_name}", json=cfg, timeout=10)
            if resp.status_code == 200:
                logging.info(f"[COLLECTION] Создана {self.collection_name}")
                return True
            logging.error(f"[COLLECTION] Ошибка создания: {resp.status_code} {resp.text}")
            return False
        except Exception as e:
            logging.error(f"[COLLECTION] Исключение при создании: {e}")
            return False

    def upsert_points(self, points: List[Dict[str, Any]]) -> bool:
        try:
            payload = {"points": points}
            resp = requests.put(f"{self.url}/collections/{self.collection_name}/points", json=payload, timeout=30)
            return resp.status_code == 200
        except Exception:
            return False


class FeaturesEmbeddingGenerator:
    """Генерация эмбеддингов для коллекции с полями: категория, наименование, основные характеристики (материал, цвет, размер)."""

    def __init__(self, qdrant_url: str = "http://localhost:6333", extract_features: bool = False):
        self.qdrant_url = qdrant_url.rstrip('/')
        self.qdrant = SimpleQdrantClient(self.qdrant_url)
        self.embedding_service = UniversalEmbeddingService()
        self.collection_name = COLLECTION_NAME
        self.extract_features = extract_features

        # Конфиг БД — строго как в generate_embeddings_name_category.py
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

    # ---------------------- DB ----------------------
    def _connect_db(self):
        if self.db_connection:
            return
        self.db_connection = pymysql.connect(**self.db_config)

    def _fetch_rows(self, limit: Optional[int] = None, offset: int = 0) -> List[Dict[str, Any]]:
        self._connect_db()
        sql = (
            "SELECT c.id AS product_id, c.name AS product_name, c.short AS short_desc, c.text AS full_text, "
            "cat.name AS category_name "
            "FROM catalog c "
            "LEFT JOIN category cat ON c.category_id = cat.id "
            "WHERE c.name IS NOT NULL AND c.name <> '' "
            "ORDER BY c.id ASC "
        )
        if limit is not None:
            sql += "LIMIT %s OFFSET %s"
            params = (int(limit), int(offset))
        else:
            params = None

        with self.db_connection.cursor() as cursor:
            cursor.execute(sql, params) if params else cursor.execute(sql)
            return list(cursor.fetchall())

    # ---------------------- Deduplication ----------------------
    def _remove_duplicates_by_name(self, rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        seen: Dict[str, Dict[str, Any]] = {}
        duplicates_count = 0
        for row in rows:
            name = (row.get('product_name') or '').strip()
            if not name:
                continue
            key = name.lower()
            if key in seen:
                # keep minimal id
                existing = seen[key]
                if row.get('product_id', 10**18) < existing.get('product_id', 10**18):
                    seen[key] = row
                duplicates_count += 1
            else:
                seen[key] = row
        unique_rows = list(seen.values())
        logger.info(f"[DEDUP] Найдено дубликатов по name: {duplicates_count}")
        logger.info(f"[DEDUP] Уникальных товаров после фильтрации: {len(unique_rows)}")
        return unique_rows

    # ---------------------- Extraction ----------------------
    def _clean_text(self, text: Optional[str]) -> str:
        if not text:
            return ""
        t = text.strip()
        # Very light cleanup; avoid heavy normalization
        t = t.replace("\r", " ").replace("\n", " ")
        return t

    async def _extract_features_llm(self, short_desc: str, full_text: str) -> Tuple[str, str, str]:
        """LLM-экстракция: материал, цвет, размер через YandexGPT completion. Возвращает (material, color, size)."""
        source = (short_desc + " \n" + full_text).strip()
        if not source:
            return "", "", ""

        api_key = os.getenv('YANDEX_GPT_API_KEY')
        folder_id = os.getenv('YANDEX_GPT_FOLDER_ID')
        if not api_key or not folder_id:
            logger.warning("YANDEX_GPT_* не заданы, пропускаю извлечение характеристик")
            return "", "", ""

        system_prompt = (
            "Ты помощник, который вытягивает ТОЛЬКО три характеристики товара из текста. "
            "Если данных нет — верни пустые строки. Ответ строго JSON с ключами material,color,size."
        )
        user_prompt = (
            "Текст описания товара:\n" + source + "\n\n"
            "Извлеки кратко: material (напр. фарфор, стекло, хлопок), color (напр. белый), size (напр. 200 мл, 20x30 см)."
        )

        try:
            model_uri = f"gpt://{folder_id}/yandexgpt/latest"
            payload = {
                "modelUri": model_uri,
                "completionOptions": {"stream": False, "temperature": 0.1, "maxTokens": 200},
                "messages": [
                    {"role": "system", "text": system_prompt},
                    {"role": "user", "text": user_prompt}
                ]
            }
            resp = requests.post(
                "https://llm.api.cloud.yandex.net/foundationModels/v1/completion",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                json=payload,
                timeout=30,
                proxies={"http": None, "https": None}
            )
            if resp.status_code != 200:
                raise RuntimeError(f"YandexGPT completion HTTP {resp.status_code}: {resp.text[:200]}")

            data = resp.json()
            text = ""
            try:
                # Yandex completion returns alternatives[0].message.text
                text = (data.get("result", {}).get("alternatives", [{}])[0]
                        .get("message", {}).get("text", ""))
            except Exception:
                text = ""

            # Try to locate JSON in the reply
            parsed: Dict[str, Any] = {}
            if text:
                # simple heuristic: find first '{' ... '}'
                start = text.find('{')
                end = text.rfind('}')
                if start != -1 and end != -1 and end > start:
                    try:
                        parsed = json.loads(text[start:end+1])
                    except Exception:
                        parsed = {}

            material = (parsed.get("material") or "").strip() if isinstance(parsed, dict) else ""
            color = (parsed.get("color") or "").strip() if isinstance(parsed, dict) else ""
            size = (parsed.get("size") or "").strip() if isinstance(parsed, dict) else ""
            return material, color, size
        except Exception as e:
            logger.warning(f"LLM extract failed, fallback to blank features: {e}")
            return "", "", ""

    def _build_embedding_text(self, category: str, name: str, material: str, color: str, size: str) -> str:
        lines: List[str] = []
        if category:
            lines.append(f"Категория: {category}")
        lines.append(f"Наименование товара: {name}")
        feat_lines: List[str] = []
        if material:
            feat_lines.append(f"- Материал: {material}")
        if color:
            feat_lines.append(f"- Цвет: {color}")
        if size:
            feat_lines.append(f"- Размер: {size}")
        if feat_lines:
            lines.append("Основные характеристики:")
            lines.extend(feat_lines)
        return "\n".join(lines)

    # ---------------------- Qdrant ----------------------
    def _ensure_collection(self, vector_size: int):
        if not self.qdrant.test_connection():
            logger.error("[QDRANT] Нет соединения с Qdrant")
            raise RuntimeError("Qdrant unavailable")
        if not self.qdrant.create_collection(vector_size=vector_size):
            raise RuntimeError("Cannot create Qdrant collection")

    async def _embed_text(self, text: str) -> List[float]:
        emb = await self.embedding_service.generate_embedding(text, method=EmbeddingMethod.YANDEX_GPT)
        return emb.embedding

    async def process_batch(self, rows: List[Dict[str, Any]]):
        if not rows:
            return
        points: List[Dict[str, Any]] = []
        vector_size: Optional[int] = None

        for idx, row in enumerate(rows, start=1):
            pid = row.get("product_id")
            name = (row.get("product_name") or "").strip()
            if not name:
                continue
            category = (row.get("category_name") or "").strip()
            short_desc = self._clean_text(row.get("short_desc"))
            full_text = self._clean_text(row.get("full_text"))

            if self.extract_features:
                material, color, size = await self._extract_features_llm(short_desc, full_text)
            else:
                material, color, size = "", "", ""

            text_for_embedding = self._build_embedding_text(category, name, material, color, size)
            vector = await self._embed_text(text_for_embedding)
            if vector_size is None:
                vector_size = len(vector)

            payload = {
                "product_id": pid,
                "product_name": name,
                "category_name": category,
                "material": material,
                "color": color,
                "size": size,
                "embedding_text": text_for_embedding,
            }

            # Создаём числовой id по аналогии
            numeric_id = int(f"{pid}000")
            points.append({
                "id": numeric_id,
                "vector": vector,
                "payload": payload,
            })

            if idx % 10 == 0:
                logger.info(f"[BATCH PROGRESS] обработано {idx}/{len(rows)} в текущем батче")

        if not points:
            return

        self._ensure_collection(vector_size or 256)
        if not self.qdrant.upsert_points(points):
            logger.error("[QDRANT] Ошибка вставки точек")

    async def run(self, limit: Optional[int] = None, batch_size: int = 100, dry_run: bool = False):
        logger.info("=" * 80)
        logger.info("ГЕНЕРАЦИЯ: name + category + features")
        logger.info("=" * 80)

        try:
            # Загрузка всех строк (как в рабочем скрипте)
            self._connect_db()
            cursor = self.db_connection.cursor()
            query = (
                "SELECT c.id AS product_id, c.name AS product_name, c.short AS short_desc, c.text AS full_text, "
                "cat.name AS category_name FROM catalog c LEFT JOIN category cat ON c.category_id = cat.id"
            )
            if limit:
                query += f" LIMIT {int(limit)}"
            cursor.execute(query)
            rows = list(cursor.fetchall())
            logger.info(f"Загружено товаров: {len(rows)}")

            # Удаляем дубликаты по названию (как в рабочем скрипте)
            rows = self._remove_duplicates_by_name(rows)

            if dry_run:
                for row in rows[:5]:
                    logger.info(f"[DRY RUN] {row.get('product_id')} - {row.get('product_name')}")
                return

            # Батчево
            for i in range(0, len(rows), batch_size):
                batch = rows[i:i+batch_size]
                logger.info(f"Батч {i//batch_size+1}/{(len(rows)+batch_size-1)//batch_size}: {len(batch)}")
                await self.process_batch(batch)
                time.sleep(0.2)
        finally:
            if self.db_connection:
                self.db_connection.close()
                logger.info("[DB] Соединение закрыто")


if __name__ == "__main__":
    import argparse
    import asyncio

    parser = argparse.ArgumentParser(description='Генерация эмбеддингов name+category+features')
    parser.add_argument('--limit', type=int, help='Ограничить количество товаров')
    parser.add_argument('--batch-size', type=int, default=100, help='Размер батча')
    parser.add_argument('--dry-run', action='store_true', help='Тестовый запуск без генерации')
    parser.add_argument('--qdrant-url', type=str, default='http://localhost:6333', help='URL Qdrant')
    parser.add_argument('--extract-features', action='store_true', help='Извлекать material/color/size через LLM')
    args = parser.parse_args()

    gen = FeaturesEmbeddingGenerator(qdrant_url=args.qdrant_url, extract_features=args.extract_features)
    asyncio.run(gen.run(limit=args.limit, batch_size=args.batch_size, dry_run=args.dry_run))


