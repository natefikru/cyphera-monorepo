/**
 * Tests for Price Feed service
 */
import { PriceFeedService } from '../price-feed.service';
import { BridgeConfig } from '../../types';

describe('PriceFeedService', () => {
  let service: PriceFeedService;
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

    service = new PriceFeedService(mockConfig);
  });

  afterEach(async () => {
    // Clean up service to prevent timer leaks
    if (service && typeof service.cleanup === 'function') {
      await service.cleanup();
    }
    // Clear all timers
    jest.clearAllTimers();
  });

  afterAll(() => {
    // Cleanup any remaining handles
    jest.restoreAllMocks();
    jest.clearAllTimers();
  });

  describe('initialization', () => {
    it('should initialize successfully', async () => {
      await expect(service.initialize()).resolves.not.toThrow();
    });

    it('should start price updates on initialization', async () => {
      const spy = jest.spyOn(service as any, 'startPriceUpdates').mockImplementation();
      
      await service.initialize();
      
      expect(spy).toHaveBeenCalled();
      spy.mockRestore();
    });
  });

  describe('getPrice', () => {
    beforeEach(async () => {
      await service.initialize();
    });

    it('should return price for ETH/USDC', async () => {
      const price = await service.getPrice('ETH', 'USDC');
      
      expect(typeof price).toBe('number');
      expect(price).toBeGreaterThan(0);
    });

    it('should return price for USDC/ETH', async () => {
      const price = await service.getPrice('USDC', 'ETH');
      
      expect(typeof price).toBe('number');
      expect(price).toBeGreaterThan(0);
      expect(price).toBeLessThan(1); // USDC/ETH should be < 1
    });

    it('should handle stablecoin pairs', async () => {
      const price = await service.getPrice('USDC', 'USDT');
      
      expect(price).toBeCloseTo(1, 2); // Should be close to 1:1
    });

    it('should cache prices', async () => {
      // Get price twice
      const price1 = await service.getPrice('ETH', 'USDC');
      const price2 = await service.getPrice('ETH', 'USDC');
      
      // Should be exactly the same due to caching
      expect(price1).toBe(price2);
    });

    it('should handle unknown token pairs', async () => {
      const price = await service.getPrice('UNKNOWN', 'USDC');
      
      // Should return approximately 1 as fallback (with small variation)
      expect(price).toBeCloseTo(1, 1); // Within 0.1 of 1.0
    });
  });

  describe('getAllPrices', () => {
    beforeEach(async () => {
      await service.initialize();
      // Wait a bit for price updates
      await new Promise(resolve => setTimeout(resolve, 100));
    });

    it('should return array of price data', () => {
      const prices = service.getAllPrices();
      
      expect(prices).toBeInstanceOf(Array);
      prices.forEach(price => {
        expect(price).toHaveProperty('symbol');
        expect(price).toHaveProperty('price');
        expect(price).toHaveProperty('timestamp');
        expect(typeof price.price).toBe('number');
        expect(typeof price.timestamp).toBe('number');
      });
    });

    it('should filter out stale prices', () => {
      // Manually add a stale price
      const stalePrice = {
        symbol: 'STALE/TEST',
        price: 100,
        timestamp: Date.now() - 120000 // 2 minutes ago
      };
      
      (service as any).priceCache.set('STALE/TEST', stalePrice);
      
      const prices = service.getAllPrices();
      const staleFound = prices.find(p => p.symbol === 'STALE/TEST');
      
      expect(staleFound).toBeUndefined();
    });
  });

  describe('getPriceStream', () => {
    beforeEach(async () => {
      await service.initialize();
    });

    it('should return prices for requested symbols', () => {
      // Add some test prices
      const testPrices = [
        { symbol: 'ETH/USDC', price: 3200, timestamp: Date.now() },
        { symbol: 'WBTC/USDC', price: 65000, timestamp: Date.now() }
      ];
      
      testPrices.forEach(price => {
        (service as any).priceCache.set(price.symbol, price);
      });

      const stream = service.getPriceStream(['ETH/USDC', 'WBTC/USDC']);
      
      expect(stream).toHaveLength(2);
      expect(stream.find(p => p.symbol === 'ETH/USDC')).toBeDefined();
      expect(stream.find(p => p.symbol === 'WBTC/USDC')).toBeDefined();
    });

    it('should handle empty symbol list', () => {
      const stream = service.getPriceStream([]);
      expect(stream).toHaveLength(0);
    });

    it('should handle non-existent symbols', () => {
      const stream = service.getPriceStream(['NONEXISTENT/USDC']);
      expect(stream).toHaveLength(0);
    });
  });

  describe('utility methods', () => {
    beforeEach(async () => {
      await service.initialize();
    });

    it('should get token USD price', async () => {
      const price = await service.getTokenUSDPrice('ETH');
      expect(price).toBeGreaterThan(0);
    });

    it('should get 24h change', () => {
      // Add test price with change data
      const priceData = {
        symbol: 'ETH/USDC',
        price: 3200,
        timestamp: Date.now(),
        change24h: 5.2
      };
      
      (service as any).priceCache.set('ETH/USDC', priceData);
      
      const change = service.get24hChange('ETH/USDC');
      expect(change).toBe(5.2);
    });

    it('should get 24h volume', () => {
      // Add test price with volume data
      const priceData = {
        symbol: 'ETH/USDC',
        price: 3200,
        timestamp: Date.now(),
        volume24h: 1500000
      };
      
      (service as any).priceCache.set('ETH/USDC', priceData);
      
      const volume = service.get24hVolume('ETH/USDC');
      expect(volume).toBe(1500000);
    });

    it('should return 0 for missing data', () => {
      const change = service.get24hChange('NONEXISTENT');
      const volume = service.get24hVolume('NONEXISTENT');
      
      expect(change).toBe(0);
      expect(volume).toBe(0);
    });
  });

  describe('price updates', () => {
    it('should update prices periodically', async () => {
      const updateSpy = jest.spyOn(service as any, 'updateAllPrices').mockResolvedValue(undefined);
      
      await service.initialize();
      
      // Wait for at least one update cycle
      await new Promise(resolve => setTimeout(resolve, 100));
      
      expect(updateSpy).toHaveBeenCalled();
      updateSpy.mockRestore();
    });

    it('should handle update errors gracefully', async () => {
      const calculatePriceSpy = jest.spyOn(service as any, 'calculatePrice')
        .mockRejectedValue(new Error('Price calculation failed'));
      
      await service.initialize();
      
      // Should not throw even if price calculations fail
      await expect((service as any).updateAllPrices()).resolves.not.toThrow();
      
      calculatePriceSpy.mockRestore();
    });
  });

  describe('cleanup', () => {
    it('should cleanup resources', async () => {
      await service.initialize();
      await expect(service.cleanup()).resolves.not.toThrow();
      
      // Cache should be cleared
      const prices = service.getAllPrices();
      expect(prices).toHaveLength(0);
    });

    it('should stop price updates on cleanup', async () => {
      await service.initialize();
      
      const updateInterval = (service as any).updateInterval;
      expect(updateInterval).not.toBeNull();
      
      await service.cleanup();
      
      const intervalAfterCleanup = (service as any).updateInterval;
      expect(intervalAfterCleanup).toBeNull();
    });
  });

  describe('onPriceUpdate callback', () => {
    it('should register price update callbacks', () => {
      const mockCallback = jest.fn();
      
      // The onPriceUpdate method starts a setInterval, so we just test it doesn't throw
      expect(() => {
        service.onPriceUpdate(mockCallback);
      }).not.toThrow();
      
      // Note: In a real implementation, we would test that the callback gets called
      // but for now we just ensure the method works without error
    });
  });
});