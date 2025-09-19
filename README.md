# Chat AI Widget

AI-чат виджет для e-commerce сайтов с поддержкой ИИ.

## Запуск

### Установить переменные окружения
- .env.docker (на основе env.example)
- backend/.env (на основе backend/.env.sample)
- frontend/.env.development (на основе frontend/.env.sample)

### База данных
```bash
docker compose up -d
```

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows
pip install -r requirements.txt
python launch.py
```

### Frontend
```bash
cd frontend
npm install
npm start
```

Откройте http://localhost:3000 в браузере.