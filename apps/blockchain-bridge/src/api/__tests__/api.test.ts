/**
 * Tests for API endpoints
 */
import request from 'supertest';
import express from 'express';
import { createApiRouter } from '../index';

// Mock services
const mockServices = {
  uniswapService: {
    getSupportedTokens: jest.fn().mockReturnValue([
      { symbol: 'ETH', name: 'Ethereum', address: '0x0000000000000000000000000000000000000000', decimals: 18 },
      { symbol: 'USDC', name: 'USD Coin', address: '0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913', decimals: 6 }
    ]),
    getQuote: jest.fn().mockResolvedValue({
      success: true,
      quote: {
        tokenIn: 'ETH',
        tokenOut: 'USDC',
        amountIn: '1.0',
        estimatedOut: '3200.000000',
        minAmountOut: '3136.000000',
        bestFee: '0.05%',
        slippage: '2%',
        priceImpact: '~0.1%'
      }
    }),
    executeSwap: jest.fn().mockResolvedValue({
      success: true,
      transaction: {
        hash: '0xabcdef1234567890',
        blockNumber: 12345,
        gasUsed: '150000',
        status: 'success'
      },
      swap: {
        tokenIn: 'ETH',
        tokenOut: 'USDC',
        amountIn: '1.0',
        minAmountOut: '3136.000000',
        actualGasUsed: '150000',
        poolUsed: '0x1111111111111111111111111111111111111111',
        feeUsed: '0.05%'
      }
    })
  },
  priceFeedService: {
    getPrice: jest.fn().mockResolvedValue(3200.5),
    getAllPrices: jest.fn().mockReturnValue([
      { symbol: 'ETH/USDC', price: 3200.5, timestamp: Date.now() }
    ]),
    getPriceStream: jest.fn().mockReturnValue([])
  },
  transactionService: {
    getTransactionStatus: jest.fn().mockResolvedValue({
      hash: '0xabcdef1234567890',
      status: 'confirmed',
      blockNumber: 12345,
      gasUsed: '150000',
      gasPrice: '20000000000',
      value: '1.0',
      logs: []
    }),
    getBalances: jest.fn().mockResolvedValue([
      { symbol: 'ETH', balance: '1.0', decimals: 18, address: '0x0000000000000000000000000000000000000000' },
      { symbol: 'USDC', balance: '1000.000000', decimals: 6, address: '0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913' }
    ]),
    getNetworkInfo: jest.fn().mockResolvedValue({
      chainId: 8453,
      name: 'Base Mainnet',
      rpcUrl: 'https://mainnet.base.org',
      blockNumber: 12345,
      gasPrice: '20000000000'
    }),
    getGasPrices: jest.fn().mockResolvedValue({
      slow: '16.0',
      standard: '20.0',
      fast: '30.0'
    }),
    trackTransaction: jest.fn()
  },
  healthService: {
    checkHealth: jest.fn().mockResolvedValue({
      status: 'healthy',
      service: 'cyphera-blockchain-bridge',
      wallet: '0x1234567890123456789012345678901234567890',
      chainId: 8453,
      timestamp: Date.now(),
      checks: {
        rpc: true,
        wallet: true,
        contracts: true,
        cache: true
      }
    })
  }
};

describe('API Endpoints', () => {
  let app: express.Application;

  beforeEach(() => {
    app = express();
    app.use(express.json());
    app.use('/', createApiRouter(mockServices));
  });

  describe('GET /health', () => {
    it('should return healthy status', async () => {
      const response = await request(app)
        .get('/health')
        .expect(200);

      expect(response.body.status).toBe('healthy');
      expect(response.body.service).toBe('cyphera-blockchain-bridge');
      expect(response.body.chainId).toBe(8453);
    });

    it('should handle health check failures', async () => {
      mockServices.healthService.checkHealth.mockRejectedValueOnce(new Error('Health check failed'));

      const response = await request(app)
        .get('/health')
        .expect(503);

      expect(response.body.status).toBe('unhealthy');
      expect(response.body.error).toBeDefined();
    });
  });

  describe('GET /tokens', () => {
    it('should return supported tokens', async () => {
      const response = await request(app)
        .get('/tokens')
        .expect(200);

      expect(response.body.success).toBe(true);
      expect(response.body.tokens).toBeInstanceOf(Array);
      expect(response.body.tokens).toHaveLength(2);
      
      const ethToken = response.body.tokens.find((t: any) => t.symbol === 'ETH');
      expect(ethToken).toBeDefined();
      expect(ethToken.decimals).toBe(18);
    });

    it('should handle service errors', async () => {
      mockServices.uniswapService.getSupportedTokens.mockImplementationOnce(() => {
        throw new Error('Service error');
      });

      const response = await request(app)
        .get('/tokens')
        .expect(500);

      expect(response.body.success).toBe(false);
      expect(response.body.error).toBeDefined();
    });
  });

  describe('POST /quote', () => {
    it('should return price quote', async () => {
      const response = await request(app)
        .post('/quote')
        .send({
          tokenIn: 'ETH',
          tokenOut: 'USDC',
          amountIn: '1.0',
          slippage: 2
        })
        .expect(200);

      expect(response.body.success).toBe(true);
      expect(response.body.quote.tokenIn).toBe('ETH');
      expect(response.body.quote.tokenOut).toBe('USDC');
      expect(response.body.quote.estimatedOut).toBe('3200.000000');
    });

    it('should validate required fields', async () => {
      const response = await request(app)
        .post('/quote')
        .send({
          tokenIn: 'ETH'
          // Missing tokenOut and amountIn
        })
        .expect(400);

      expect(response.body.success).toBe(false);
      expect(response.body.error).toContain('Missing required fields');
    });

    it('should handle quote service errors', async () => {
      mockServices.uniswapService.getQuote.mockRejectedValueOnce(new Error('Quote failed'));

      const response = await request(app)
        .post('/quote')
        .send({
          tokenIn: 'ETH',
          tokenOut: 'USDC',
          amountIn: '1.0'
        })
        .expect(500);

      expect(response.body.success).toBe(false);
    });
  });

  describe('POST /swap', () => {
    it('should execute swap successfully', async () => {
      const response = await request(app)
        .post('/swap')
        .send({
          tokenIn: 'ETH',
          tokenOut: 'USDC',
          amountIn: '1.0',
          minAmountOut: '3136.000000',
          slippage: 2
        })
        .expect(200);

      expect(response.body.success).toBe(true);
      expect(response.body.transaction.hash).toBe('0xabcdef1234567890');
      expect(response.body.swap.tokenIn).toBe('ETH');
      
      // Should track transaction
      expect(mockServices.transactionService.trackTransaction).toHaveBeenCalledWith('0xabcdef1234567890');
    });

    it('should validate swap parameters', async () => {
      const response = await request(app)
        .post('/swap')
        .send({
          tokenIn: 'ETH'
          // Missing required fields
        })
        .expect(400);

      expect(response.body.success).toBe(false);
      expect(response.body.error).toContain('Missing required fields');
    });

    it('should handle swap failures', async () => {
      mockServices.uniswapService.executeSwap.mockResolvedValueOnce({
        success: false,
        error: 'Insufficient liquidity'
      });

      const response = await request(app)
        .post('/swap')
        .send({
          tokenIn: 'ETH',
          tokenOut: 'USDC',
          amountIn: '1000000.0', // Huge amount
          minAmountOut: '1000000.0'
        })
        .expect(200);

      expect(response.body.success).toBe(false);
      expect(response.body.error).toBe('Insufficient liquidity');
    });
  });

  describe('POST /quote/eth-to-usdc (legacy)', () => {
    it('should support legacy endpoint format', async () => {
      const response = await request(app)
        .post('/quote/eth-to-usdc')
        .send({ ethAmount: '1.0' })
        .expect(200);

      expect(response.body.success).toBe(true);
      expect(response.body.quote.ethAmount).toBe('1.0');
      expect(response.body.quote.estimatedUSDC).toBe('3200.000000');
    });

    it('should validate ethAmount parameter', async () => {
      const response = await request(app)
        .post('/quote/eth-to-usdc')
        .send({})
        .expect(400);

      expect(response.body.error).toBe('ethAmount is required');
    });
  });

  describe('POST /wrap-eth', () => {
    it('should wrap ETH to WETH', async () => {
      const response = await request(app)
        .post('/wrap-eth')
        .send({ ethAmount: '0.1' })
        .expect(200);

      expect(response.body.success).toBe(true);
      expect(response.body.wrap.ethAmount).toBe('0.1');
      expect(response.body.wrap.wethReceived).toBe('0.1');
    });

    it('should validate ethAmount parameter', async () => {
      const response = await request(app)
        .post('/wrap-eth')
        .send({})
        .expect(400);

      expect(response.body.error).toBe('ethAmount is required');
    });
  });

  describe('GET /tx/:hash', () => {
    it('should return transaction status', async () => {
      const response = await request(app)
        .get('/tx/0xabcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890')
        .expect(200);

      expect(response.body.success).toBe(true);
      expect(response.body.transaction.hash).toBe('0xabcdef1234567890');
      expect(response.body.transaction.status).toBe('success');
    });

    it('should validate transaction hash format', async () => {
      const response = await request(app)
        .get('/tx/invalid-hash')
        .expect(400);

      expect(response.body.error).toContain('Invalid transaction hash format');
    });
  });

  describe('GET /balances', () => {
    it('should return wallet balances', async () => {
      const response = await request(app)
        .get('/balances')
        .expect(200);

      expect(response.body.success).toBe(true);
      expect(response.body.balances).toBeDefined();
      expect(response.body.balances.eth).toBe('1.0');
      expect(response.body.balances.usdc).toBe('1000.000000');
    });
  });

  describe('GET /network', () => {
    it('should return network information', async () => {
      const response = await request(app)
        .get('/network')
        .expect(200);

      expect(response.body.success).toBe(true);
      expect(response.body.network.chainId).toBe(8453);
      expect(response.body.network.name).toBe('Base Mainnet');
    });
  });

  describe('GET /gas-prices', () => {
    it('should return gas price tiers', async () => {
      const response = await request(app)
        .get('/gas-prices')
        .expect(200);

      expect(response.body.success).toBe(true);
      expect(response.body.gasPrices.slow).toBe('16.0');
      expect(response.body.gasPrices.standard).toBe('20.0');
      expect(response.body.gasPrices.fast).toBe('30.0');
    });
  });

  describe('GET /prices', () => {
    it('should return current prices', async () => {
      const response = await request(app)
        .get('/prices')
        .expect(200);

      expect(response.body.success).toBe(true);
      expect(response.body.prices).toBeInstanceOf(Array);
    });
  });

  describe('GET /price/:tokenA/:tokenB', () => {
    it('should return specific token pair price', async () => {
      const response = await request(app)
        .get('/price/ETH/USDC')
        .expect(200);

      expect(response.body.success).toBe(true);
      expect(response.body.pair).toBe('ETH/USDC');
      expect(response.body.price).toBe(3200.5);
    });
  });

  describe('GET /stats', () => {
    it('should return service statistics', async () => {
      const response = await request(app)
        .get('/stats')
        .expect(200);

      expect(response.body.success).toBe(true);
      expect(response.body.stats.service).toBe('cyphera-blockchain-bridge');
      expect(response.body.stats.uptime).toBeGreaterThanOrEqual(0);
    });
  });

  describe('error handling', () => {
    it('should handle service unavailable scenarios', async () => {
      // Mock all services to fail
      Object.values(mockServices).forEach(service => {
        Object.values(service).forEach(method => {
          if (typeof method === 'function') {
            method.mockRejectedValue(new Error('Service unavailable'));
          }
        });
      });

      const response = await request(app)
        .get('/health')
        .expect(503);

      expect(response.body.status).toBe('unhealthy');
    });

    it('should handle malformed JSON requests', async () => {
      await request(app)
        .post('/quote')
        .set('Content-Type', 'application/json')
        .send('{ invalid json }')
        .expect(400);

      // Express should handle malformed JSON automatically
    });

    it('should handle missing request body', async () => {
      const response = await request(app)
        .post('/swap')
        .expect(400);

      expect(response.body.success).toBe(false);
      expect(response.body.error).toContain('Missing required fields');
    });
  });

  describe('CORS and security', () => {
    it('should handle preflight requests', async () => {
      // Express without CORS middleware returns 200 for OPTIONS, not 204
      await request(app)
        .options('/quote')
        .expect(200);
    });
  });

  describe('legacy compatibility', () => {
    it('should maintain backward compatibility with existing endpoints', async () => {
      // Reset all mocks to ensure clean state after error handling tests
      jest.clearAllMocks();
      
      // Re-setup all mock services with proper responses
      mockServices.uniswapService.getSupportedTokens = jest.fn().mockReturnValue([
        { symbol: 'ETH', name: 'Ethereum', address: '0x0000000000000000000000000000000000000000', decimals: 18 },
        { symbol: 'USDC', name: 'USD Coin', address: '0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913', decimals: 6 }
      ]);
      
      mockServices.uniswapService.getQuote = jest.fn().mockResolvedValue({
        success: true,
        quote: {
          tokenIn: 'ETH',
          tokenOut: 'USDC', 
          amountIn: '1.0',
          estimatedOut: '3200.000000',
          minAmountOut: '3136.000000',
          bestFee: '0.05%',
          slippage: '2%',
          priceImpact: '~0.1%'
        }
      });

      mockServices.uniswapService.executeSwap = jest.fn().mockResolvedValue({
        success: true,
        transaction: {
          hash: '0xabcdef1234567890',
          blockNumber: 12345,
          gasUsed: '150000',
          status: 'success'
        },
        swap: {
          tokenIn: 'ETH',
          tokenOut: 'WETH',
          amountIn: '0.1',
          minAmountOut: '0.1',
          actualGasUsed: '150000',
          poolUsed: '0x1111111111111111111111111111111111111111',
          feeUsed: '0%'
        }
      });

      mockServices.transactionService.trackTransaction = jest.fn();

      // Test legacy ETH-USDC endpoint
      const legacyResponse = await request(app)
        .post('/quote/eth-to-usdc')
        .send({ ethAmount: '1.0' })
        .expect(200);

      expect(legacyResponse.body.success).toBe(true);
      expect(legacyResponse.body.quote.ethAmount).toBe('1.0');

      // Test wrap ETH endpoint
      const wrapResponse = await request(app)
        .post('/wrap-eth')
        .send({ ethAmount: '0.1' })
        .expect(200);

      expect(wrapResponse.body.success).toBe(true);
      expect(wrapResponse.body.wrap.ethAmount).toBe('0.1');
    });
  });
});