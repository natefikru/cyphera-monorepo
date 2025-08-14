# 🏠 Cyphera Trading Engine - Local Development Guide

This guide helps you run the complete Cyphera AI Trading Engine locally for development and testing.

## 🚀 Quick Start

### Prerequisites
1. **Node.js 20+** - For AgentKit service and delegation server
2. **.NET SDK 9.0+** - For trading engine
3. **PostgreSQL** - For delegation server database
4. **Docker** (optional) - For easy PostgreSQL setup

### 1-Minute Setup
```bash
# 1. Copy environment template
cp apps/trading-engine/.env.template .env

# 2. Add your API keys to .env (see API_KEYS_SETUP_GUIDE.md)
# Minimum required: BASE_MAINNET_RPC_URL

# 3. Start PostgreSQL (if not running)
docker-compose up -d postgres

# 4. Start all services
./scripts/dev-local.sh
```

## 🎯 What Gets Started

### Core Services
- **🔗 Delegation Server** (port 3001) - Smart account management
- **🤖 AgentKit Service** (port 3002) - AI signal generation  
- **📊 Trading Engine** (C#/.NET) - Trading algorithms and execution

### API Providers (Integrated)
- **📊 Pyth Network** - Real-time price feeds
- **🦙 DeFiLlama** - Protocol TVL and volume data
- **🐦 Twitter** - Social sentiment analysis (requires API key)
- **🧠 AgentKit** - AI trading signals (mock implementation)

## 🔧 Service Details

### Delegation Server (localhost:3001)
**Purpose:** Manages MetaMask delegation and smart account operations
**Status:** Uses your existing `/apps/delegation-server/`
**Dependencies:** PostgreSQL, your delegation package

### AgentKit Service (localhost:3002)
**Purpose:** Aggregates AI signals from multiple data providers
**Endpoints:**
- `GET /health` - Service health check
- `GET /providers/status` - Check all provider connections
- `POST /signals/generate` - Generate AI trading signals
- `GET /market/:symbol` - Get market data for symbol
- `WS /` - Real-time signal updates

### Trading Engine (C#/.NET)
**Purpose:** Executes MACD trading algorithm with AI enhancement
**Location:** `/apps/trading-engine/`
**Run:** `cd apps/trading-engine && dotnet run`

## 🧪 Testing Your Setup

### 1. Check All Services
```bash
# Check delegation server
curl http://localhost:3001/health

# Check AgentKit service
curl http://localhost:3002/health

# Check provider status
curl http://localhost:3002/providers/status
```

### 2. Generate AI Signals
```bash
# Generate MACD signals for ETH/USD
curl -X POST http://localhost:3002/signals/generate \
  -H "Content-Type: application/json" \
  -d '{"symbol":"ETHUSD","strategy":"MACD"}'
```

### 3. Get Market Data
```bash
# Get current market data
curl http://localhost:3002/market/ETHUSD
```

### 4. Run Trading Algorithm
```bash
cd apps/trading-engine
dotnet run lean/Algorithms/BaseChainMACDAlgorithm.cs
```

## 📊 Data Providers

### Real Data (Free Tier)
- **Pyth Network** ✅ No API key required
- **DeFiLlama** ✅ No API key required  

### Enhanced Data (API Keys Required)
- **Twitter Sentiment** - Requires `TWITTER_BEARER_TOKEN`
- **Alchemy On-Chain** - Requires `ALCHEMY_API_KEY`

### Mock Data (Always Available)
When API keys aren't configured, services automatically use realistic mock data:
- Mock price feeds with realistic volatility
- Simulated sentiment scores
- Generated TVL and volume data

## 🔍 Debugging

### Service Logs
```bash
# Watch delegation server logs
tail -f /tmp/cyphera-delegation-server.log

# Watch AgentKit service logs  
tail -f /tmp/cyphera-agentkit-service.log

# Trading engine logs are in console
```

### Common Issues

**"Connection refused" errors:**
- Ensure PostgreSQL is running: `docker-compose up -d postgres`
- Check if ports 3001/3002 are available

**"Invalid API key" warnings:**
- Expected for optional services (Twitter, Alchemy)
- Services will use mock data automatically

**Trading engine compilation errors:**
- Ensure .NET SDK is installed: `dotnet --version`
- Run `dotnet restore` in `/apps/trading-engine/`

## 🎛️ Configuration

### Environment Variables (.env)
```bash
# Required
BASE_MAINNET_RPC_URL=https://base-mainnet.infura.io/v3/YOUR_PROJECT_ID

# Optional (services will use mock data if missing)
TWITTER_BEARER_TOKEN=your-twitter-token
ALCHEMY_API_KEY=your-alchemy-key
COINBASE_AGENTKIT_API_KEY=your-agentkit-key

# Service URLs (defaults shown)
DELEGATION_SERVICE_URL=http://localhost:3001
AGENTKIT_SERVICE_URL=http://localhost:3002
```

### Trading Parameters
```bash
# Algorithm tuning
DEFAULT_SLIPPAGE=0.005
AI_SIGNAL_WEIGHT=0.3
MIN_CONFIDENCE_THRESHOLD=0.6
MACD_FAST_PERIOD=12
MACD_SLOW_PERIOD=26
MACD_SIGNAL_PERIOD=9
```

## 🏗️ Development Workflow

### 1. Data Provider Development
- Modify providers in `/apps/agentkit-service/src/providers/`
- Test with: `curl http://localhost:3002/providers/status`

### 2. Trading Algorithm Development  
- Modify algorithms in `/apps/trading-engine/lean/Algorithms/`
- Test with: `cd apps/trading-engine && dotnet run`

### 3. Integration Testing
- Use WebSocket for real-time signal testing
- Modify signal generation logic in AgentKit service
- Test end-to-end signal → algorithm → execution flow

## 🚀 Next Steps

Once you have the local environment running:

1. **Customize Algorithms** - Modify MACD parameters and add new indicators
2. **Enhance AI Signals** - Integrate real Coinbase AgentKit
3. **Add New Providers** - Twitter, Farcaster, custom data sources
4. **Build Trading UI** - Web interface for monitoring and control
5. **Deploy to Cloud** - Scale to production infrastructure

## 🔒 Security Notes

- **Never commit API keys** - Use .env files (git ignored)
- **Rotate exposed keys** - The keys shared earlier are compromised
- **Use testnet first** - Set `USE_TESTNET=true` for safe testing
- **Monitor usage** - Track API rate limits and costs

---

**🎉 You now have a complete local AI trading engine running with real data providers and smart account integration!**

For detailed API setup instructions, see: `API_KEYS_SETUP_GUIDE.md`  
For security configuration, see: `SECURITY_ENVIRONMENT_SUMMARY.md`