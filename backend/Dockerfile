FROM python:3.12-slim

WORKDIR /app

# Установка системных зависимостей
RUN apt-get update && apt-get install -y \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Копирование файлов зависимостей
COPY requirements.txt .

# Установка Python зависимостей
RUN pip install --upgrade pip && pip install --no-cache-dir -r requirements.txt

# Копирование исходного кода
COPY . .

# Создание директории для логов
RUN mkdir -p /app/logs

# Исправление окончаний строк для startup.sh и установка прав на выполнение
RUN sed -i 's/\r$//' /app/startup.sh && \
    chmod +x /app/startup.sh

# Экспонирование порта
EXPOSE 8000

# Команда запуска (используем bash явно)
CMD ["/bin/bash", "/app/startup.sh"] 