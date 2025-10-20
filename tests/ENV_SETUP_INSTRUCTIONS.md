# 📋 INSTRUCTIONS: How to create .env files

## 🎯 Where .env files should be located

### For local development:
```
C:\Users\Asus\Documents\Job\kd-chat-ai-widget\.env
```

### For Docker:
```
C:\Users\Asus\Documents\Job\kd-chat-ai-widget\.env.docker
```

## 🔧 How to create .env files

### 1. Create .env for local development:

**Step 1:** Copy `env.example` to `.env`
```bash
copy env.example .env
```

**Step 2:** Edit `.env` with your values:
```bash
# .env - Local development environment

# Service configuration
BACKEND_SERVICE_NAME=chat_backend
ASSETS_BASE_URL=http://localhost:8085

# AI Provider (yandex or ollama)
AI_PROVIDER=yandex

# PostgreSQL Database
POSTGRES_DB=chat_ai
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_secure_password_here
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432

# MySQL Database (for products)
MYSQL_DB=kultura
MYSQL_USER=kultura_user
MYSQL_PASSWORD=your_secure_password_here
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306

# YandexGPT API (if using yandex provider)
YANDEX_GPT_API_KEY=your_yandex_gpt_api_key_here
YANDEX_GPT_FOLDER_ID=your_yandex_folder_id_here
YANDEX_GPT_MODEL=yandexgpt-lite

# Ollama (if using ollama provider)
OLLAMA_MODEL=gpt-oss:20b
OLLAMA_BASE_URL=http://localhost:11434

# CORS settings
CORS_ORIGINS=http://localhost:3000,http://localhost:8080

# Logging
LOG_LEVEL=INFO

# API Version
API_VERSION=v1
```

### 2. Create .env.docker for Docker:

**Step 1:** Copy `env.example` to `.env.docker`
```bash
copy env.example .env.docker
```

**Step 2:** Edit `.env.docker` for Docker environment:
```bash
# .env.docker - Docker environment

# Service configuration
BACKEND_SERVICE_NAME=chat_backend
ASSETS_BASE_URL=http://localhost:8085

# AI Provider
AI_PROVIDER=yandex

# PostgreSQL Database (Docker container names)
POSTGRES_DB=chat_ai
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_secure_password_here
POSTGRES_HOST=chat_postgres
POSTGRES_PORT=5432

# MySQL Database (Docker container names)
MYSQL_DB=kultura
MYSQL_USER=kultura_user
MYSQL_PASSWORD=your_secure_password_here
MYSQL_HOST=mysql
MYSQL_PORT=3306

# YandexGPT API
YANDEX_GPT_API_KEY=your_yandex_gpt_api_key_here
YANDEX_GPT_FOLDER_ID=your_yandex_folder_id_here
YANDEX_GPT_MODEL=yandexgpt-lite

# Ollama
OLLAMA_MODEL=gpt-oss:20b
OLLAMA_BASE_URL=http://localhost:11434

# CORS settings
CORS_ORIGINS=http://localhost:3000,http://localhost:8080

# Logging
LOG_LEVEL=INFO

# API Version
API_VERSION=v1
```

## 🔍 How tests access .env files

### Configuration loading order:
1. **Environment variables** (highest priority)
2. **`.env` file** in project root
3. **Default values** (lowest priority)

### Path resolution:
```python
# In backend/app/core/config.py
model_config = SettingsConfigDict(
    env_file=".env",  # Looks for .env in project root
    extra="ignore",
)
```

**Project root:** `C:\Users\Asus\Documents\Job\kd-chat-ai-widget\`
**Config looks for:** `C:\Users\Asus\Documents\Job\kd-chat-ai-widget\.env`

### Test scripts behavior:
- **Mock environment variables** - tests use hardcoded values
- **Real .env file** - when running actual LLM tests
- **Environment override** - can override via system env vars

## 🚀 Quick setup for testing

### Option 1: Use environment variables
```bash
# Set environment variables directly
set AI_PROVIDER=yandex
set YANDEX_GPT_API_KEY=your_key
set YANDEX_GPT_FOLDER_ID=your_folder_id
python backend/tests/quick_llm_test.py
```

### Option 2: Create .env file
```bash
# Copy template
copy env.example .env

# Edit with your values
notepad .env

# Run tests
python backend/tests/quick_llm_test.py
```

### Option 3: Use Docker
```bash
# Create .env.docker
copy env.example .env.docker

# Edit with your values
notepad .env.docker

# Run with Docker
docker-compose up
```

## ⚠️ Important notes

1. **Never commit .env files** - they contain sensitive data
2. **Use .env.example as template** - it shows required variables
3. **Different files for different environments** - .env for local, .env.docker for Docker
4. **Environment variables override .env** - system env vars have priority
5. **Tests use mock values** - unless you want to test real LLM

## 🎯 For LLM testing specifically

### Required variables for YandexGPT:
```bash
AI_PROVIDER=yandex
YANDEX_GPT_API_KEY=your_api_key
YANDEX_GPT_FOLDER_ID=your_folder_id
YANDEX_GPT_MODEL=yandexgpt-lite
```

### Required variables for Ollama:
```bash
AI_PROVIDER=ollama
OLLAMA_MODEL=gpt-oss:20b
OLLAMA_BASE_URL=http://localhost:11434
```

### Test without real API keys:
Tests use mock values by default, so they work without real API keys for testing the code structure.

