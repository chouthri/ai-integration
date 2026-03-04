#!/bin/bash

# AI Integration Platform - Setup Script
# This script helps with initial setup and deployment

set -e

echo "==================================="
echo "AI Integration Platform Setup"
echo "==================================="
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed. Please install Docker Desktop first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "Error: Docker Compose is not installed."
    exit 1
fi

echo "✓ Docker and Docker Compose are installed"
echo ""

# Check if .env file exists
if [ ! -f .env ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo "✓ Created .env file"
    echo ""
    echo "⚠️  IMPORTANT: Please edit .env and add your ANTHROPIC_API_KEY"
    echo ""
    read -p "Press Enter when you've added your API key to .env..."
fi

# Generate secure keys if not present
if grep -q "your-secret-key-change-in-production" .env; then
    echo "Generating secure SECRET_KEY..."
    SECRET_KEY=$(openssl rand -hex 32)
    sed -i.bak "s/your-secret-key-change-in-production/$SECRET_KEY/" .env
    echo "✓ Generated SECRET_KEY"
fi

if grep -q "your-32-byte-encryption-key-here" .env; then
    echo "Generating secure ENCRYPTION_KEY..."
    ENCRYPTION_KEY=$(openssl rand -base64 32 | tr -d '\n')
    sed -i.bak "s|your-32-byte-encryption-key-here|$ENCRYPTION_KEY|" .env
    echo "✓ Generated ENCRYPTION_KEY"
fi

# Clean up backup files
rm -f .env.bak

echo ""
echo "Starting services with Docker Compose..."
docker-compose up -d

echo ""
echo "Waiting for Oracle Database to initialize (this may take 5-10 minutes on first run)..."
echo "You can monitor progress with: docker-compose logs -f oracle"
echo ""

# Wait for Oracle to be ready
max_attempts=60
attempt=0
while [ $attempt -lt $max_attempts ]; do
    if docker exec ai-integration-oracle sqlplus -L system/YourStrongPassword123@//localhost:1521/FREEPDB1 as sysdba <<< "SELECT 1 FROM DUAL;" &> /dev/null; then
        echo "✓ Oracle Database is ready!"
        break
    fi
    attempt=$((attempt + 1))
    echo -n "."
    sleep 10
done

if [ $attempt -eq $max_attempts ]; then
    echo ""
    echo "⚠️  Oracle is taking longer than expected. Please check logs: docker-compose logs oracle"
    exit 1
fi

echo ""
echo "Initializing database schema..."
docker exec -i ai-integration-oracle sqlplus system/YourStrongPassword123@FREEPDB1 < database/schema.sql

echo ""
echo "Loading sample data..."
docker exec -i ai-integration-oracle sqlplus system/YourStrongPassword123@FREEPDB1 < database/init_data.sql

echo ""
echo "==================================="
echo "Setup Complete!"
echo "==================================="
echo ""
echo "Access the application:"
echo "  Frontend:        http://localhost:3000"
echo "  Backend API:     http://localhost:8000"
echo "  API Docs:        http://localhost:8000/docs"
echo "  Celery Monitor:  http://localhost:5555"
echo ""
echo "Useful commands:"
echo "  View logs:       docker-compose logs -f"
echo "  Stop services:   docker-compose down"
echo "  Restart:         docker-compose restart"
echo ""
echo "Next steps:"
echo "  1. Open http://localhost:3000 in your browser"
echo "  2. Create connectors for your systems"
echo "  3. Build your first integration"
echo ""
