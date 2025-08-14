# Cyphera Blockchain Bridge

Unified blockchain bridge service for the Cyphera multi-agent trading system. This service provides a single API for all blockchain operations including DEX trading, price feeds, and smart contract interactions.

## Architecture

The blockchain bridge serves as the central hub for all blockchain operations, providing a TypeScript/JavaScript interface that leverages official SDKs and proven libraries:

```
┌─────────────────────────────────────────────────────────┐
│                 Python Trading Agents                   │
│              (Technical, Risk, Sentiment)               │
└─────────────────────┬───────────────────────────────────┘
                      │ HTTP/WebSocket/gRPC
┌─────────────────────▼───────────────────────────────────┐
│              Blockchain Bridge Service                  │
│                   (TypeScript)                          │
├─────────────────────────────────────────────────────────┤
│ • Uniswap V3 Integration    • Price Feeds              │
│ • MetaMask Delegation       • Smart Account Mgmt       │
│ • Circle SDK                • Transaction Management   │
│ • Multi-DEX Support         • WebSocket Streams        │
└─────────────────────────────────────────────────────────┘
```

## Features

### Core Services
- **Uniswap V3 Integration**: Native SDK for Base chain DEX operations
- **Price Feeds**: Real-time price data aggregation
- **Smart Account Management**: MetaMask delegation integration
- **Transaction Management**: Unified transaction execution and monitoring

### API Interfaces
- **REST API**: Standard HTTP endpoints for trading operations
- **WebSocket**: Real-time price streams and transaction updates
- **Health Monitoring**: Service health and status endpoints

### Performance Optimizations
- **Connection Pooling**: Efficient RPC connection management
- **Smart Caching**: Redis-based response caching
- **Batch Operations**: Multiple operations in single requests
- **Error Recovery**: Automatic retry and fallback mechanisms

## Installation

```bash
# Install dependencies
npm install

# Copy environment configuration
cp .env.example .env

# Configure environment variables
# - PRIVATE_KEY: Wallet private key
# - BASE_MAINNET_RPC_URL: Base chain RPC endpoint
# - REDIS_URL: Redis connection (optional)
```

## Development

```bash
# Start development server with hot reload
npm run dev

# Build TypeScript
npm run build

# Run tests
npm run test

# Type checking
npm run type-check

# Lint code
npm run lint
```

## API Documentation

### Health Check
```bash
GET /health
```

### Price Quotes
```bash
POST /quote
{
  "tokenIn": "ETH",
  "tokenOut": "USDC",
  "amountIn": "1.0"
}
```

### Execute Swap
```bash
POST /swap
{
  "tokenIn": "ETH",
  "tokenOut": "USDC",
  "amountIn": "1.0",
  "minAmountOut": "3200.0",
  "slippage": "2"
}
```

### Token Information
```bash
GET /tokens
```

### WebSocket Streams
```javascript
// Connect to price feed
const ws = new WebSocket('ws://localhost:3003/prices');
ws.send(JSON.stringify({ subscribe: ['ETH', 'USDC', 'PRIME'] }));
```

## Integration with Python Agents

The Python trading agents communicate with this bridge service through HTTP requests:

```python
# Python agent example
import aiohttp
import asyncio

class BlockchainBridge:
    def __init__(self, base_url="http://localhost:3003"):
        self.base_url = base_url
    
    async def get_quote(self, token_in: str, token_out: str, amount: float):
        async with aiohttp.ClientSession() as session:
            async with session.post(f"{self.base_url}/quote", json={
                "tokenIn": token_in,
                "tokenOut": token_out,
                "amountIn": amount
            }) as response:
                return await response.json()
```

## Configuration

### Environment Variables
- `PORT`: Service port (default: 3003)
- `BASE_MAINNET_RPC_URL`: Base chain RPC endpoint
- `PRIVATE_KEY`: Wallet private key for transaction signing
- `REDIS_URL`: Redis connection string (optional)
- `LOG_LEVEL`: Logging level (debug, info, warn, error)

### Supported Tokens
The bridge supports major Base chain tokens including:
- ETH (Native)
- WETH (Wrapped ETH)
- USDC, USDT, DAI (Stablecoins)
- WBTC, cbETH (Major assets)
- PRIME (Base ecosystem)

## Security

- Private keys are handled securely and never logged
- All external inputs are validated
- Rate limiting on all endpoints
- CORS protection for web requests
- Helmet.js security headers

## Monitoring

The service provides comprehensive monitoring:
- Health check endpoints
- Transaction status tracking
- Error logging and alerting
- Performance metrics
- Connection status monitoring

## Production Deployment

```bash
# Build production version
npm run build

# Start production server
npm start

# Use PM2 for production process management
pm2 start index.js --name blockchain-bridge
```

## Contributing

1. Follow TypeScript best practices
2. Add tests for new features
3. Use ESLint for code formatting
4. Update documentation for API changes
5. Test with Python agent integration

## License

Part of the Cyphera trading system - proprietary software.