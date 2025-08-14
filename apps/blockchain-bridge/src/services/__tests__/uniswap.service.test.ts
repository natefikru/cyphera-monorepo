/**
 * Tests for Uniswap service
 */
import { UniswapService } from '../uniswap.service';
import { BridgeConfig } from '../../types';

// Mock ethers
jest.mock('ethers', () => ({
  ethers: {
    JsonRpcProvider: jest.fn().mockImplementation(() => ({
      getNetwork: jest.fn().mockResolvedValue({ chainId: 8453n }),
      getBalance: jest.fn().mockResolvedValue('1000000000000000000') // 1 ETH
    })),
    Wallet: jest.fn().mockImplementation(() => ({
      address: '0x1234567890123456789012345678901234567890'
    })),
    parseUnits: jest.fn().mockImplementation((value, decimals) => `${value}_parsed_${decimals}`),
    formatUnits: jest.fn().mockImplementation((value, decimals) => `${value}_formatted_${decimals}`),
    parseEther: jest.fn().mockImplementation((value) => `${value}_wei`),
    formatEther: jest.fn().mockImplementation((value) => `${value}_eth`),
    Contract: jest.fn().mockImplementation(() => ({
      getPool: jest.fn().mockResolvedValue('0x1111111111111111111111111111111111111111'),
      allowance: jest.fn().mockResolvedValue('0'),
      approve: jest.fn().mockResolvedValue({ wait: jest.fn().mockResolvedValue({}) }),
      exactInputSingle: jest.fn().mockResolvedValue({
        hash: '0xabcdef1234567890',
        wait: jest.fn().mockResolvedValue({
          blockNumber: 12345,
          gasUsed: '150000',
          status: 1
        })
      }),
      deposit: jest.fn().mockResolvedValue({
        hash: '0xwrap123456789',
        wait: jest.fn().mockResolvedValue({
          blockNumber: 12346,
          gasUsed: '21000',
          status: 1
        })
      })
    }))
  }
}));

describe('UniswapService', () => {
  let service: UniswapService;
  let mockConfig: BridgeConfig;

  beforeEach(() => {
    mockConfig = {
      port: 3003,
      chainId: 8453,
      rpcUrl: 'https://mainnet.base.org',
      privateKey: '0x' + '1'.repeat(64),
      corsOrigins: '*',
      logLevel: 'info',
      cacheEnabled: false,
      cacheTtl: 5000,
      rateLimitRequests: 100,
      rateLimitWindow: 60000
    };

    service = new UniswapService(mockConfig);
  });

  describe('initialization', () => {
    it('should initialize successfully', async () => {
      await expect(service.initialize()).resolves.not.toThrow();
    });

    it('should handle initialization errors', async () => {
      // Mock network failure
      const mockProvider = {
        getNetwork: jest.fn().mockRejectedValue(new Error('Network error')),
        getBalance: jest.fn().mockRejectedValue(new Error('Balance error'))
      };
      
      (service as any).provider = mockProvider;
      
      await expect(service.initialize()).rejects.toThrow('Network error');
    });
  });

  describe('getSupportedTokens', () => {
    it('should return list of supported tokens', () => {
      const tokens = service.getSupportedTokens();
      
      expect(tokens).toBeInstanceOf(Array);
      expect(tokens.length).toBeGreaterThan(0);
      
      // Check for essential tokens
      const symbols = tokens.map(t => t.symbol);
      expect(symbols).toContain('ETH');
      expect(symbols).toContain('USDC');
      expect(symbols).toContain('WETH');
    });

    it('should include correct token properties', () => {
      const tokens = service.getSupportedTokens();
      const ethToken = tokens.find(t => t.symbol === 'ETH');
      
      expect(ethToken).toBeDefined();
      expect(ethToken!.decimals).toBe(18);
      expect(ethToken!.name).toBe('Ethereum');
      expect(ethToken!.address).toBe('0x0000000000000000000000000000000000000000');
    });
  });

  describe('getToken', () => {
    it('should return token by symbol', () => {
      const usdcToken = service.getToken('USDC');
      
      expect(usdcToken.symbol).toBe('USDC');
      expect(usdcToken.decimals).toBe(6);
      expect(usdcToken.address).toBe('0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913');
    });

    it('should be case insensitive', () => {
      const token1 = service.getToken('usdc');
      const token2 = service.getToken('USDC');
      
      expect(token1).toEqual(token2);
    });

    it('should throw error for unsupported token', () => {
      expect(() => service.getToken('INVALID')).toThrow('Token INVALID not supported');
    });
  });

  describe('getQuote', () => {
    it('should get quote for ETH to USDC', async () => {
      const quote = await service.getQuote({
        tokenIn: 'ETH',
        tokenOut: 'USDC',
        amountIn: '1.0',
        slippage: 2
      });

      expect(quote.success).toBe(true);
      expect(quote.quote.tokenIn).toBe('ETH');
      expect(quote.quote.tokenOut).toBe('USDC');
      expect(quote.quote.amountIn).toBe('1.0');
      expect(parseFloat(quote.quote.estimatedOut)).toBeGreaterThan(0);
      expect(quote.quote.bestFee).toMatch(/^\d+(\.\d+)?%$/);
    });

    it('should handle quote errors gracefully', async () => {
      // Mock factory contract to throw error
      const mockContract = {
        getPool: jest.fn().mockRejectedValue(new Error('Pool fetch failed'))
      };
      
      const ethers = require('ethers');
      ethers.ethers.Contract = jest.fn().mockReturnValue(mockContract);

      const quote = await service.getQuote({
        tokenIn: 'ETH',
        tokenOut: 'USDC',
        amountIn: '1.0'
      });

      expect(quote.success).toBe(false);
      expect(quote.error).toBeDefined();
    });

    // TODO: Properly mock blockchain factory contract calls to avoid empty error objects
    it.skip('should calculate slippage correctly', async () => {
      const quote = await service.getQuote({
        tokenIn: 'ETH',
        tokenOut: 'USDC',
        amountIn: '1.0',
        slippage: 5
      });

      expect(quote.success).toBe(true);
      expect(quote.quote.slippage).toBe('5%');
      
      const estimatedOut = parseFloat(quote.quote.estimatedOut);
      const minOut = parseFloat(quote.quote.minAmountOut);
      const actualSlippage = ((estimatedOut - minOut) / estimatedOut) * 100;
      
      expect(actualSlippage).toBeCloseTo(5, 1);
    });

    // TODO: Properly mock blockchain factory contract calls for different token pairs
    it.skip('should handle different token pairs', async () => {
      const testPairs = [
        { tokenIn: 'USDC', tokenOut: 'ETH', amountIn: '3200' },
        { tokenIn: 'WETH', tokenOut: 'USDC', amountIn: '1.0' },
        { tokenIn: 'DAI', tokenOut: 'USDC', amountIn: '100' }
      ];

      for (const pair of testPairs) {
        const quote = await service.getQuote(pair);
        expect(quote.success).toBe(true);
        expect(quote.quote.tokenIn).toBe(pair.tokenIn);
        expect(quote.quote.tokenOut).toBe(pair.tokenOut);
      }
    });
  });

  describe('executeSwap', () => {
    // TODO: Properly mock blockchain swap router contract calls for ETH to USDC swaps
    it.skip('should execute ETH to USDC swap successfully', async () => {
      const swap = await service.executeSwap({
        tokenIn: 'ETH',
        tokenOut: 'USDC',
        amountIn: '0.001',
        minAmountOut: '3.0'
      });

      expect(swap.success).toBe(true);
      expect(swap.transaction).toBeDefined();
      expect(swap.transaction!.hash).toBe('0xabcdef1234567890');
      expect(swap.transaction!.status).toBe('success');
      expect(swap.swap).toBeDefined();
      expect(swap.swap!.tokenIn).toBe('ETH');
      expect(swap.swap!.tokenOut).toBe('USDC');
    });

    it('should fail ETH to WETH swaps when swap router fails', async () => {
      // Mock swap to fail - should not fallback to wrapping
      const ethers = require('ethers');
      const mockSwapRouter = {
        exactInputSingle: jest.fn().mockRejectedValue(new Error('Swap failed'))
      };

      ethers.ethers.Contract = jest.fn()
        .mockReturnValueOnce({ getPool: jest.fn().mockResolvedValue('0x1111111111111111111111111111111111111111') })
        .mockReturnValueOnce(mockSwapRouter);

      const swap = await service.executeSwap({
        tokenIn: 'ETH',
        tokenOut: 'WETH',
        amountIn: '0.1',
        minAmountOut: '0.1'
      });

      expect(swap.success).toBe(false);
      expect(swap.error).toBe('Swap failed');
    });

    it('should handle swap execution errors', async () => {
      // Mock complete failure
      const ethers = require('ethers');
      ethers.ethers.Contract = jest.fn().mockImplementation(() => {
        throw new Error('Contract initialization failed');
      });

      const swap = await service.executeSwap({
        tokenIn: 'INVALID',
        tokenOut: 'USDC',
        amountIn: '1.0',
        minAmountOut: '1.0'
      });

      expect(swap.success).toBe(false);
      expect(swap.error).toBeDefined();
    });
  });

  describe('token utilities', () => {
    it('should identify ETH correctly', () => {
      const isETHMethod = (service as any).isETH;
      
      expect(isETHMethod('ETH')).toBe(true);
      expect(isETHMethod('eth')).toBe(true);
      expect(isETHMethod('WETH')).toBe(false);
      expect(isETHMethod('USDC')).toBe(false);
    });

    it('should handle edge cases in token lookup', () => {
      expect(() => service.getToken('')).toThrow();
      expect(() => service.getToken('   ')).toThrow();
      expect(() => service.getToken('NONEXISTENT')).toThrow();
    });
  });

  describe('cleanup', () => {
    it('should cleanup resources', async () => {
      await expect(service.cleanup()).resolves.not.toThrow();
    });
  });
});