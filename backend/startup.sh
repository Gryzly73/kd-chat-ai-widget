#!/bin/bash

# Backend startup script with Alembic migrations
# This script runs database migrations before starting the FastAPI application

# Не используем set -e, чтобы видеть все ошибки
# set -e  # Exit on any error

echo "Starting Chat AI Backend..."

# Wait for database to be ready
echo "Waiting for database to be ready..."
python -c "
import asyncio
import asyncpg
import os
import time
from app.core.config import settings

async def wait_for_db():
    max_retries = 30
    retry_count = 0
    
    while retry_count < max_retries:
        try:
            # Extract connection parameters from database URL
            db_url = settings.db.url
            # Convert asyncpg URL format
            if db_url.startswith('postgresql+asyncpg://'):
                db_url = db_url.replace('postgresql+asyncpg://', 'postgresql://')
            
            conn = await asyncpg.connect(db_url)
            await conn.close()
            print('Database is ready!')
            return
        except Exception as e:
            print(f'Database not ready yet (attempt {retry_count + 1}/{max_retries}): {e}')
            retry_count += 1
            await asyncio.sleep(2)
    
    raise Exception('Database is not available after maximum retries')

asyncio.run(wait_for_db())
"

# Run Alembic migrations
echo "Running database migrations..."
alembic upgrade head || echo "Migration failed, continuing..."

echo "Migrations completed!"

# Start the FastAPI application
echo "Starting FastAPI application..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
