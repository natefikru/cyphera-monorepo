/**
 * Price feed service for real-time market data
 */
import { BridgeConfig, PriceStreamData } from '../types';
import { logger } from '../utils/logger';

export class PriceFeedService {
  private readonly config: BridgeConfig; // For potential future use
  // private provider: ethers.JsonRpcProvider; // For future use
  private priceCache: Map<string, PriceStreamData> = new Map();
  private updateInterval: NodeJS.Timeout | null = null;
  private callbackIntervals: NodeJS.Timeout[] = [];

  // Price feed intervals
  private readonly UPDATE_INTERVAL = 30000; // 30 seconds
  private readonly CACHE_TTL = 60000; // 1 minute

  constructor(config: BridgeConfig) {
    this.config = config;
    // this.provider = new ethers.JsonRpcProvider(config.rpcUrl); // For future use
    
    // Use config for logging level settings
    logger.debug(`Price feed service initialized with chainId: ${this.config.chainId}`);
  }

  async initialize(): Promise<void> {
    try {
      // Initialize price feeds
      await this.updateAllPrices();
      
      // Start periodic price updates
      this.startPriceUpdates();
      
      logger.info('Price feed service initialized');
    } catch (error) {
      logger.error('Failed to initialize price feed service:', error);
      throw error;
    }
  }

  async cleanup(): Promise<void> {
    if (this.updateInterval) {
      clearInterval(this.updateInterval);
      this.updateInterval = null;
    }
    
    // Clean up callback intervals
    this.callbackIntervals.forEach(interval => clearInterval(interval));
    this.callbackIntervals = [];
    
    this.priceCache.clear();
    logger.info('Price feed service cleaned up');
  }

  /**
   * Get current price for a token pair
   */
  async getPrice(tokenA: string, tokenB: string): Promise<number> {
    const pairKey = `${tokenA.toUpperCase()}/${tokenB.toUpperCase()}`;
    
    // Check cache first
    const cached = this.priceCache.get(pairKey);
    if (cached && (Date.now() - cached.timestamp) < this.CACHE_TTL) {
      return cached.price;
    }

    // Calculate price based on pair
    const price = await this.calculatePrice(tokenA, tokenB);
    
    // Cache the result
    this.priceCache.set(pairKey, {
      symbol: pairKey,
      price,
      timestamp: Date.now()
    });

    return price;
  }

  /**
   * Get all cached prices
   */
  getAllPrices(): PriceStreamData[] {
    const now = Date.now();
    return Array.from(this.priceCache.values()).filter(
      data => (now - data.timestamp) < this.CACHE_TTL
    );
  }

  /**
   * Get price stream data for WebSocket clients
   */
  getPriceStream(symbols: string[]): PriceStreamData[] {
    return symbols
      .map(symbol => this.priceCache.get(symbol))
      .filter((data): data is PriceStreamData => data !== undefined);
  }

  /**
   * Calculate price using simple estimation
   * In production, this should use oracle feeds like Chainlink
   */
  private async calculatePrice(tokenA: string, tokenB: string): Promise<number> {
    const tokenAUpper = tokenA.toUpperCase();
    const tokenBUpper = tokenB.toUpperCase();

    // Simple price mapping (should be replaced with oracle feeds)
    const basePrices: Record<string, number> = {
      'ETH': 3200,
      'WETH': 3200,
      'BTC': 65000,
      'WBTC': 65000,
      'USDC': 1.0,
      'USDT': 1.0,
      'DAI': 1.0,
      'PRIME': 15.5, // Example price
      'CBETH': 3250
    };

    const priceA = basePrices[tokenAUpper] || 1;
    const priceB = basePrices[tokenBUpper] || 1;

    // Add some realistic price variation (±0.5%)
    const variation = (Math.random() - 0.5) * 0.01; // ±0.5%
    const price = (priceA / priceB) * (1 + variation);

    return Number(price.toFixed(8));
  }

  /**
   * Start periodic price updates
   */
  private startPriceUpdates(): void {
    this.updateInterval = setInterval(async () => {
      try {
        await this.updateAllPrices();
      } catch (error) {
        logger.error('Price update error:', error);
      }
    }, this.UPDATE_INTERVAL);

    logger.info(`Started price updates every ${this.UPDATE_INTERVAL}ms`);
  }

  /**
   * Update all tracked prices
   */
  private async updateAllPrices(): Promise<void> {
    const mainPairs = [
      'ETH/USDC',
      'WETH/USDC',
      'WBTC/USDC',
      'PRIME/USDC',
      'cbETH/USDC',
      'USDC/USDT',
      'ETH/DAI'
    ];

    for (const pair of mainPairs) {
      try {
        const [tokenA, tokenB] = pair.split('/');
        const price = await this.calculatePrice(tokenA, tokenB);
        
        const priceData: PriceStreamData = {
          symbol: pair,
          price,
          timestamp: Date.now(),
          volume24h: Math.random() * 1000000, // Mock volume
          change24h: (Math.random() - 0.5) * 10 // Mock 24h change
        };

        this.priceCache.set(pair, priceData);
      } catch (error) {
        logger.error(`Failed to update price for ${pair}:`, error);
      }
    }

    logger.debug(`Updated ${mainPairs.length} price pairs`);
  }

  /**
   * Get token price in USD
   */
  async getTokenUSDPrice(symbol: string): Promise<number> {
    return await this.getPrice(symbol, 'USDC');
  }

  /**
   * Get 24h price change
   */
  get24hChange(symbol: string): number {
    const data = this.priceCache.get(symbol);
    return data?.change24h || 0;
  }

  /**
   * Get 24h volume
   */
  get24hVolume(symbol: string): number {
    const data = this.priceCache.get(symbol);
    return data?.volume24h || 0;
  }

  /**
   * Subscribe to price updates (for WebSocket)
   */
  onPriceUpdate(callback: (prices: PriceStreamData[]) => void): void {
    // This would typically integrate with WebSocket service
    // For now, we'll call the callback periodically
    const interval = setInterval(() => {
      callback(this.getAllPrices());
    }, 5000); // Update WebSocket clients every 5 seconds
    
    // Track the interval so it can be cleaned up
    this.callbackIntervals.push(interval);
  }
}