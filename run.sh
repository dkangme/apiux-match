#!/bin/bash
set -e

# ----------------------------------------------------------------------------
#  Apiux Match — zero-intervention startup script
# ----------------------------------------------------------------------------

cd "$(dirname "$0")"

# 1. Check that Docker is available and running
docker info > /dev/null 2>&1 || {
    echo "❌ Docker is not running. Please start Docker and try again."
    exit 1
}

# 2. Create .env from .env.example if it doesn't exist
if [ ! -f .env ]; then
    if [ -f .env.example ]; then
        cp .env.example .env
        echo "✓ .env created from .env.example"
    else
        echo "⚠️  .env.example not found, proceeding without .env"
    fi
fi

# 3. Build and start all services in detached mode
echo "🚀 Building and starting Apiux Match..."
docker compose up --build -d

# 4. Wait until all services report healthy (max 120 seconds)
echo "⏳ Waiting for all services to become healthy..."
MAX_WAIT=120
ELAPSED=0
REQUIRED_SERVICES=3
while [ $ELAPSED -lt $MAX_WAIT ]; do
    HEALTHY_COUNT=$(docker compose ps --format json 2>/dev/null | \
        grep '"Health":"healthy"' | wc -l | tr -d ' ')
    if [ "$HEALTHY_COUNT" -ge "$REQUIRED_SERVICES" ]; then
        echo "✅ All services are healthy!"
        break
    fi
    sleep 2
    ELAPSED=$((ELAPSED + 2))
done

if [ $ELAPSED -ge $MAX_WAIT ]; then
    echo "⚠️  Timeout waiting for services to become healthy. Check logs with 'docker compose logs'."
    exit 1
fi

echo ""
echo "✅ Apiux Match is ready!"
echo "   Frontend  → http://localhost:3000"
echo "   Backend   → http://localhost:8000/health"
echo "   Mock APIs → http://localhost:8001/health"
