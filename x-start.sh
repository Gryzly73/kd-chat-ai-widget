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

# Ensure docker network exists
NETWORK_NAME="chat_kd_network"
if ! docker network inspect "$NETWORK_NAME" >/dev/null 2>&1; then
    echo "Docker network $NETWORK_NAME not found. Creating..."
    if docker network create "$NETWORK_NAME" >/dev/null; then
        echo "Docker network $NETWORK_NAME created."
    else
        echo "Failed to create docker network $NETWORK_NAME"
        exit 1
    fi
else
    echo "Docker network $NETWORK_NAME already exists."
fi

# Stop existing containers and start services
docker compose down
docker compose --env-file .env.docker up --build -d

echo "Chat AI Widget started successfully!"
echo "Widget Demo: http://localhost:8080"
echo "Backend API: http://localhost:8000"
echo "API Docs: http://localhost:8000/api/v1/docs" 