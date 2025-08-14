# Crypto Trading Agents

Multi-agent AI trading system for Base chain cryptocurrencies using OpenAI Agents SDK.

## Overview

This system implements a multi-agent architecture for automated crypto trading on Base L2:

- **Technical Agent**: MACD-based technical analysis using validated C# strategy
- **Market Data Agent**: Real-time data collection from Uniswap bridge service  
- **Sentiment Agent**: Social sentiment analysis (Twitter, Farcaster, news)
- **Risk Management Agent**: Kelly Criterion position sizing and risk assessment
- **Portfolio Manager**: Final trading decisions and execution coordination

## Hybrid Architecture

- **Python Agents**: Core multi-agent orchestration using OpenAI Agents SDK
- **TypeScript Bridge**: Blockchain operations via existing Uniswap bridge service
- **C# Trading Engine**: Validated MACD implementation and trade execution

## Installation

```bash
# Install OpenAI Agents SDK (from openai-agents-python directory)
cd ../../openai-agents-python
pip install -e .

# Install additional dependencies
pip install numpy httpx requests

# Return to trading agents directory
cd ../apps/crypto-trading-agents
```

## Usage

```bash
# Run the multi-agent trading system
python main.py

# Test individual agents
python -m agents.technical_agent
python -m agents.market_data_agent
python -m agents.sentiment_agent
python -m agents.risk_agent
```

## Integration Points

- **Bridge Service**: `http://localhost:3003` (Node.js Uniswap bridge)
- **Trading Engine**: `apps/trading-engine/` (C# MACD implementation)
- **AgentKit Service**: Future TypeScript smart account operations

## Configuration

Copy `.env.example` to `.env` and configure:

```env
OPENAI_API_KEY=your_key_here
BRIDGE_SERVICE_URL=http://localhost:3003
TRADING_ENGINE_URL=http://localhost:8080
```