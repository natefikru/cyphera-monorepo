/**
 * Health monitoring service
 */
import { ethers } from 'ethers';
import { BridgeConfig, HealthResponse } from '../types';
import { logger } from '../utils/logger';

interface ServiceDependencies {
  uniswap: any;
  priceFeed: any;
  transaction: any;
}

export class HealthService {
  private config: BridgeConfig;
  private provider: ethers.JsonRpcProvider;
  private wallet: ethers.Wallet;
  // private services: ServiceDependencies;
  private lastHealthCheck: HealthResponse | null = null;

  constructor(config: BridgeConfig, _services: ServiceDependencies) {
    this.config = config;
    this.provider = new ethers.JsonRpcProvider(config.rpcUrl);
    this.wallet = new ethers.Wallet(config.privateKey, this.provider);
    // this.services = services; // Unused for now
  }

  /**
   * Perform comprehensive health check
   */
  async checkHealth(): Promise<HealthResponse> {
    const startTime = Date.now();
    
    try {
      // Check RPC connection
      const rpcHealthy = await this.checkRPC();
      
      // Check wallet
      const walletHealthy = await this.checkWallet();
      
      // Check smart contracts
      const contractsHealthy = await this.checkContracts();
      
      // Check cache (if enabled)
      const cacheHealthy = this.config.cacheEnabled ? await this.checkCache() : true;

      // Determine overall status
      const checks = {
        rpc: rpcHealthy,
        wallet: walletHealthy,
        contracts: contractsHealthy,
        cache: cacheHealthy
      };

      const allHealthy = Object.values(checks).every(Boolean);
      const anyFailed = Object.values(checks).some(check => check === false);

      let status: 'healthy' | 'degraded' | 'unhealthy';
      if (allHealthy) {
        status = 'healthy';
      } else if (anyFailed && (checks.rpc && checks.wallet)) {
        status = 'degraded'; // Core functions work but some features may be limited
      } else {
        status = 'unhealthy';
      }

      const healthResponse: HealthResponse = {
        status,
        service: 'cyphera-blockchain-bridge',
        wallet: this.wallet.address,
        chainId: this.config.chainId,
        timestamp: Date.now(),
        checks
      };

      this.lastHealthCheck = healthResponse;
      
      const duration = Date.now() - startTime;
      logger.debug(`Health check completed in ${duration}ms`, { status, checks });

      return healthResponse;

    } catch (error) {
      logger.error('Health check failed:', error);
      
      const healthResponse: HealthResponse = {
        status: 'unhealthy',
        service: 'cyphera-blockchain-bridge',
        wallet: this.wallet.address,
        chainId: this.config.chainId,
        timestamp: Date.now(),
        checks: {
          rpc: false,
          wallet: false,
          contracts: false,
          cache: false
        }
      };

      this.lastHealthCheck = healthResponse;
      return healthResponse;
    }
  }

  /**
   * Get last cached health check result
   */
  getLastHealthCheck(): HealthResponse | null {
    return this.lastHealthCheck;
  }

  /**
   * Check RPC connection
   */
  private async checkRPC(): Promise<boolean> {
    try {
      const network = await Promise.race([
        this.provider.getNetwork(),
        new Promise((_, reject) => 
          setTimeout(() => reject(new Error('RPC timeout')), 5000)
        )
      ]) as any;
      
      const expectedChainId = this.config.chainId;
      const actualChainId = Number(network.chainId);
      
      if (actualChainId !== expectedChainId) {
        logger.warn(`Chain ID mismatch: expected ${expectedChainId}, got ${actualChainId}`);
        return false;
      }

      return true;
    } catch (error) {
      logger.error('RPC health check failed:', error);
      return false;
    }
  }

  /**
   * Check wallet connectivity and balance
   */
  private async checkWallet(): Promise<boolean> {
    try {
      const balance = await Promise.race([
        this.provider.getBalance(this.wallet.address),
        new Promise((_, reject) => 
          setTimeout(() => reject(new Error('Wallet check timeout')), 3000)
        )
      ]) as bigint;

      // Warn if balance is very low (less than 0.001 ETH)
      const minBalance = ethers.parseEther('0.001');
      if (balance < minBalance) {
        logger.warn(`Low wallet balance: ${ethers.formatEther(balance)} ETH`);
        // Still considered healthy, just a warning
      }

      return true;
    } catch (error) {
      logger.error('Wallet health check failed:', error);
      return false;
    }
  }

  /**
   * Check smart contract accessibility
   */
  private async checkContracts(): Promise<boolean> {
    try {
      // Check if we can read from Uniswap factory (basic contract interaction)
      const factoryAddress = this.getFactoryAddress();
      if (!factoryAddress) return false;

      const factory = new ethers.Contract(
        factoryAddress,
        ['function owner() external view returns (address)'],
        this.provider
      );

      await Promise.race([
        factory.owner().catch(() => 'unknown'), // Some factories don't have owner()
        new Promise((_, reject) => 
          setTimeout(() => reject(new Error('Contract check timeout')), 3000)
        )
      ]);

      return true;
    } catch (error) {
      logger.error('Contract health check failed:', error);
      return false;
    }
  }

  /**
   * Check cache connectivity (if enabled)
   */
  private async checkCache(): Promise<boolean> {
    if (!this.config.cacheEnabled) {
      return true; // Not applicable
    }

    try {
      // TODO: Add Redis health check when cache is implemented
      // For now, return true
      return true;
    } catch (error) {
      logger.error('Cache health check failed:', error);
      return false;
    }
  }

  /**
   * Get factory address for current chain
   */
  private getFactoryAddress(): string | null {
    switch (this.config.chainId) {
      case 8453: // Base
        return '0x33128a8fC17869897dcE68Ed026d694621f6FDfD';
      case 1: // Ethereum
        return '0x1F98431c8aD98523631AE4a59f267346ea31F984';
      default:
        return null;
    }
  }

  /**
   * Start periodic health monitoring
   */
  startPeriodicCheck(intervalMs: number = 30000): void {
    setInterval(async () => {
      try {
        await this.checkHealth();
      } catch (error) {
        logger.error('Periodic health check error:', error);
      }
    }, intervalMs);
    
    logger.info(`Started periodic health checks every ${intervalMs}ms`);
  }
}