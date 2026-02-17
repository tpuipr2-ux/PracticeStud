#!/bin/bash

# Script for deploying Smart Practice application

set -e

echo "Starting deployment of Smart Practice application..."

# Check if .env file exists
if [ ! -f .env ]; then
    echo "Creating .env file from example..."
    cp .env.example .env
    echo "Please update the .env file with your configuration before continuing."
    echo "After updating, please run this script again."
    exit 0
fi

# Load environment variables
source .env

echo "Installing/Updating Docker and Docker Compose..."
apt update && apt install -y docker.io docker-compose

# Start Docker service
systemctl start docker
systemctl enable docker

# Add current user to docker group
usermod -aG docker $USER

echo "Setting up directories..."
mkdir -p ssl_certs logs

echo "Creating initial database setup file..."
touch init.sql

echo "Building and starting services..."
docker-compose up -d --build

echo "Waiting for services to start..."
sleep 30

echo "Checking running containers..."
docker-compose ps

echo "Setup Telegram bot webhook..."
curl -F "url=https://${DOMAIN}/bot${BOT_TOKEN}" \
  https://api.telegram.org/bot${BOT_TOKEN}/setWebhook

echo "Configure bot menu commands..."
curl -X POST \
  https://api.telegram.org/bot${BOT_TOKEN}/setMyCommands \
  -H 'Content-Type: application/json' \
  -d '{
    "commands": [
      {"command": "start", "description": "Начать работу"},
      {"command": "menu", "description": "Главное меню"}
    ]
  }'

echo "Deployment completed!"
echo "Application should be available at: https://${DOMAIN}"
echo "Bot should be available at: https://${BOT_USERNAME}"

echo "To view logs, use: docker-compose logs -f"