#!/bin/bash

# Development startup script

echo "Starting Jump AI Financial Advisor Assistant..."

# Check if .env exists
if [ ! -f .env ]; then
    echo "Warning: .env file not found. Copy .env.example to .env and configure your credentials."
    exit 1
fi

# Start with Docker Compose
echo "Starting services with Docker Compose..."
docker-compose up --build

# Alternative: Run locally
# echo "Starting PostgreSQL and Redis..."
# docker-compose up postgres redis -d

# echo "Starting backend..."
# uvicorn backend.main:app --reload --port 8000 &

# echo "Starting frontend..."
# cd frontend && npm run dev &

# wait