#!/bin/bash

# Cyphera Trading Engine - Local Development Environment
# Starts all services needed for local trading

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}🚀 Starting Cyphera Trading Engine - Local Development Environment${NC}"
echo "========================================================================"

# Check prerequisites
echo -e "${YELLOW}📋 Checking prerequisites...${NC}"

# Check if .env exists
if [ ! -f ".env" ]; then
    echo -e "${RED}❌ .env file not found${NC}"
    echo "Please copy apps/trading-engine/.env.template to .env and configure your API keys"
    exit 1
fi

# Check if PostgreSQL is running (for delegation server)
if ! pg_isready -h localhost -p 5432 >/dev/null 2>&1; then
    echo -e "${YELLOW}⚠️  PostgreSQL not running. Starting with docker-compose...${NC}"
    docker-compose up -d postgres
    sleep 3
fi

# Check if Node.js is available
if ! command -v node >/dev/null 2>&1; then
    echo -e "${RED}❌ Node.js not found. Please install Node.js 20+${NC}"
    exit 1
fi

# Check if .NET is available
if ! command -v dotnet >/dev/null 2>&1; then
    echo -e "${RED}❌ .NET not found. Please install .NET SDK${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Prerequisites check passed${NC}"
echo ""

# Function to start a service in the background
start_service() {
    local service_name="$1"
    local service_path="$2"
    local start_command="$3"
    local port="$4"
    local log_file="$5"
    
    echo -e "${BLUE}🔧 Starting $service_name on port $port...${NC}"
    
    cd "$service_path"
    
    # Kill any existing process on the port
    lsof -ti:$port | xargs kill -9 2>/dev/null || true
    
    # Start the service
    eval "$start_command" > "$log_file" 2>&1 &
    local pid=$!
    
    # Store PID for cleanup
    echo $pid > "/tmp/cyphera-$service_name.pid"
    
    # Wait a moment and check if service started
    sleep 2
    if kill -0 $pid 2>/dev/null; then
        echo -e "${GREEN}✅ $service_name started (PID: $pid)${NC}"
    else
        echo -e "${RED}❌ Failed to start $service_name${NC}"
        cat "$log_file"
        return 1
    fi
    
    cd "$PROJECT_ROOT"
}

# Function to check if a service is healthy
check_health() {
    local service_name="$1"
    local health_url="$2"
    
    echo -e "${YELLOW}🏥 Checking $service_name health...${NC}"
    
    for i in {1..10}; do
        if curl -s "$health_url" >/dev/null 2>&1; then
            echo -e "${GREEN}✅ $service_name is healthy${NC}"
            return 0
        fi
        sleep 1
    done
    
    echo -e "${RED}❌ $service_name health check failed${NC}"
    return 1
}

# Cleanup function
cleanup() {
    echo ""
    echo -e "${YELLOW}🛑 Shutting down services...${NC}"
    
    # Kill services by PID
    for service in delegation-server agentkit-service trading-engine; do
        if [ -f "/tmp/cyphera-$service.pid" ]; then
            local pid=$(cat "/tmp/cyphera-$service.pid")
            if kill -0 $pid 2>/dev/null; then
                echo -e "${YELLOW}🔪 Stopping $service (PID: $pid)${NC}"
                kill -TERM $pid 2>/dev/null || true
                sleep 2
                kill -KILL $pid 2>/dev/null || true
            fi
            rm -f "/tmp/cyphera-$service.pid"
        fi
    done
    
    echo -e "${GREEN}✅ All services stopped${NC}"
}

# Set up trap for cleanup
trap cleanup EXIT INT TERM

# Start services
echo -e "${BLUE}🚀 Starting services...${NC}"
echo ""

# 1. Start Delegation Server (port 3001)
start_service "delegation-server" \
              "apps/delegation-server" \
              "npm run dev:local" \
              "3001" \
              "/tmp/cyphera-delegation-server.log"

# 2. Start AgentKit Service (port 3002)
echo -e "${YELLOW}📦 Installing AgentKit service dependencies...${NC}"
cd apps/agentkit-service
npm install --silent
cd "$PROJECT_ROOT"

start_service "agentkit-service" \
              "apps/agentkit-service" \
              "npm run dev" \
              "3002" \
              "/tmp/cyphera-agentkit-service.log"

# 3. Build and start Trading Engine
echo -e "${YELLOW}🔨 Building Trading Engine...${NC}"
cd apps/trading-engine
export DOTNET_ROOT="/usr/local/opt/dotnet/libexec"
dotnet build --configuration Debug --verbosity quiet
cd "$PROJECT_ROOT"

# Health checks
echo ""
echo -e "${BLUE}🏥 Performing health checks...${NC}"

check_health "Delegation Server" "http://localhost:3001/health" || echo -e "${YELLOW}⚠️  Delegation server may not be fully ready${NC}"
check_health "AgentKit Service" "http://localhost:3002/health" || echo -e "${YELLOW}⚠️  AgentKit service may not be fully ready${NC}"

echo ""
echo -e "${GREEN}🎉 Cyphera Trading Engine Local Environment Started!${NC}"
echo "========================================================================"
echo -e "${BLUE}Services:${NC}"
echo "  🔗 Delegation Server:  http://localhost:3001"
echo "  🤖 AgentKit Service:   http://localhost:3002"
echo "  📊 Trading Engine:     Ready for execution"
echo ""
echo -e "${BLUE}Endpoints:${NC}"
echo "  📊 Provider Status:    http://localhost:3002/providers/status"
echo "  🧠 Generate Signals:   POST http://localhost:3002/signals/generate"
echo "  💰 Market Data:        http://localhost:3002/market/ETHUSD"
echo ""
echo -e "${BLUE}Logs:${NC}"
echo "  🔗 Delegation Server:  tail -f /tmp/cyphera-delegation-server.log"
echo "  🤖 AgentKit Service:   tail -f /tmp/cyphera-agentkit-service.log"
echo ""
echo -e "${YELLOW}💡 Testing Commands:${NC}"
echo "  # Test AI signal generation"
echo "  curl -X POST http://localhost:3002/signals/generate -H 'Content-Type: application/json' -d '{\"symbol\":\"ETHUSD\",\"strategy\":\"MACD\"}'"
echo ""
echo "  # Check all provider status"
echo "  curl http://localhost:3002/providers/status"
echo ""
echo "  # Run trading algorithm (C#)"
echo "  cd apps/trading-engine && dotnet run"
echo ""
echo -e "${BLUE}Press Ctrl+C to stop all services${NC}"

# Keep script running
while true; do
    sleep 1
done