#!/bin/bash

echo "Starting Chat AI Widget..."

# Check if .env file exists
if [ ! -f ".env.docker" ]; then
    echo "Please edit .env.docker (env.example copy as .env.docker) file with your configuration before running again!"
    exit 1
fi

# Check if docker is available
if ! command -v docker &> /dev/null; then
    echo "Docker is not installed. Please install Docker first."
    exit 1
fi

# Create directories
mkdir -p backend/logs frontend/dist

# Stop existing containers and start services
docker compose down
docker compose up -d --build

echo "Chat AI Widget started successfully!"
echo "Widget Demo: http://localhost:8080"
echo "Backend API: http://localhost:8000"
echo "API Docs: http://localhost:8000/api/v1/docs" 