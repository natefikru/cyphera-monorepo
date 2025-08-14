/**
 * Transaction monitoring and management service
 */
import { ethers } from 'ethers';
import { BridgeConfig, TransactionStatus, BalanceInfo, NetworkInfo } from '../types';
import { logger } from '../utils/logger';

export class TransactionService {
  private config: BridgeConfig;
  private provider: ethers.JsonRpcProvider;
  private wallet: ethers.Wallet;
  private transactionCache: Map<string, TransactionStatus> = new Map();
  private pendingTransactions: Set<string> = new Set();
  private monitoringInterval: NodeJS.Timeout | null = null;

  constructor(config: BridgeConfig) {
    this.config = config;
    this.provider = new ethers.JsonRpcProvider(config.rpcUrl);
    this.wallet = new ethers.Wallet(config.privateKey, this.provider);
  }

  async initialize(): Promise<void> {
    try {
      // Test provider connection
      const network = await this.provider.getNetwork();
      logger.info('Transaction service initialized', {
        chainId: Number(network.chainId),
        wallet: this.wallet.address
      });

      // Start monitoring pending transactions
      this.startTransactionMonitoring();
    } catch (error) {
      logger.error('Failed to initialize transaction service:', error);
      throw error;
    }
  }

  async cleanup(): Promise<void> {
    // Stop monitoring interval
    if (this.monitoringInterval) {
      clearInterval(this.monitoringInterval);
      this.monitoringInterval = null;
    }
    
    // Clear caches
    this.transactionCache.clear();
    this.pendingTransactions.clear();
    
    logger.info('Transaction service cleaned up');
  }

  /**
   * Get transaction status by hash
   */
  async getTransactionStatus(hash: string): Promise<TransactionStatus> {
    try {
      // Check cache first
      const cached = this.transactionCache.get(hash);
      if (cached) {
        return cached;
      }

      logger.info(`Checking transaction status: ${hash}`);

      // Get transaction receipt
      const receipt = await this.provider.getTransactionReceipt(hash);
      
      if (!receipt) {
        // Transaction not found or still pending
        const status: TransactionStatus = {
          hash,
          status: 'pending'
        };
        
        this.transactionCache.set(hash, status);
        this.pendingTransactions.add(hash);
        return status;
      }

      // Get transaction details
      const transaction = await this.provider.getTransaction(hash);
      
      const status: TransactionStatus = {
        hash: receipt.hash,
        status: receipt.status === 1 ? 'confirmed' : 'failed',
        blockNumber: receipt.blockNumber,
        gasUsed: receipt.gasUsed.toString(),
        gasPrice: transaction?.gasPrice?.toString(),
        value: ethers.formatEther(transaction?.value || '0'),
        logs: receipt.logs as any[]
      };

      // Cache the result
      this.transactionCache.set(hash, status);
      this.pendingTransactions.delete(hash);

      logger.info(`Transaction ${hash} status: ${status.status}`);
      return status;

    } catch (error: any) {
      logger.error(`Failed to get transaction status for ${hash}:`, error);
      
      const status: TransactionStatus = {
        hash,
        status: 'failed'
      };
      
      this.transactionCache.set(hash, status);
      return status;
    }
  }

  /**
   * Get wallet balances for supported tokens
   */
  async getBalances(): Promise<BalanceInfo[]> {
    try {
      const balances: BalanceInfo[] = [];

      // Get ETH balance
      const ethBalance = await this.provider.getBalance(this.wallet.address);
      balances.push({
        symbol: 'ETH',
        balance: ethers.formatEther(ethBalance),
        decimals: 18,
        address: '0x0000000000000000000000000000000000000000'
      });

      // Get token balances
      const tokenAddresses = {
        USDC: '0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913',
        WETH: '0x4200000000000000000000000000000000000006',
        USDT: '0xfde4C96c8593536E31F229EA8f37b2ADa2699bb2',
        DAI: '0x50c5725949A6F0c72E6C4a641F24049A917DB0Cb',
        WBTC: '0x1fA3F25Be52aeb8114BF93C8FCB7f9d4BD1e1241',
        PRIME: '0xfA980cEd6895AC314E7dE34Ef1bFAE90a5AdD21b'
      };

      for (const [symbol, address] of Object.entries(tokenAddresses)) {
        try {
          const decimals = this.getTokenDecimals(symbol);
          const balance = await this.getTokenBalance(address, decimals);
          
          balances.push({
            symbol,
            balance: balance.toString(),
            decimals,
            address
          });
        } catch (error) {
          logger.error(`Failed to get ${symbol} balance:`, error);
        }
      }

      return balances;

    } catch (error) {
      logger.error('Failed to get balances:', error);
      throw error;
    }
  }

  /**
   * Get network information
   */
  async getNetworkInfo(): Promise<NetworkInfo> {
    try {
      const network = await this.provider.getNetwork();
      const latestBlock = await this.provider.getBlockNumber();
      const gasPrice = await this.provider.getFeeData();

      return {
        chainId: Number(network.chainId),
        name: this.getNetworkName(Number(network.chainId)),
        rpcUrl: this.config.rpcUrl.split('/').slice(0, 3).join('/'), // Hide full URL
        blockNumber: latestBlock,
        gasPrice: gasPrice.gasPrice?.toString() || '0'
      };

    } catch (error) {
      logger.error('Failed to get network info:', error);
      throw error;
    }
  }

  /**
   * Track transaction and monitor its status
   */
  trackTransaction(hash: string): void {
    this.pendingTransactions.add(hash);
    
    // Immediately check status
    this.getTransactionStatus(hash).catch(error => {
      logger.error(`Failed to track transaction ${hash}:`, error);
    });

    logger.info(`Now tracking transaction: ${hash}`);
  }

  /**
   * Get all pending transactions
   */
  getPendingTransactions(): string[] {
    return Array.from(this.pendingTransactions);
  }

  /**
   * Start monitoring pending transactions
   */
  private startTransactionMonitoring(): void {
    this.monitoringInterval = setInterval(async () => {
      if (this.pendingTransactions.size === 0) return;

      logger.debug(`Checking ${this.pendingTransactions.size} pending transactions`);

      for (const hash of this.pendingTransactions) {
        try {
          await this.getTransactionStatus(hash);
        } catch (error) {
          logger.error(`Error monitoring transaction ${hash}:`, error);
        }
      }
    }, 10000); // Check every 10 seconds

    logger.info('Started transaction monitoring');
  }

  /**
   * Get token balance using ERC20 contract
   */
  private async getTokenBalance(tokenAddress: string, decimals: number): Promise<string> {
    const tokenContract = new ethers.Contract(
      tokenAddress,
      ['function balanceOf(address account) view returns (uint256)'],
      this.provider
    );

    const balance = await tokenContract.balanceOf(this.wallet.address);
    return ethers.formatUnits(balance, decimals);
  }

  /**
   * Get token decimals by symbol
   */
  private getTokenDecimals(symbol: string): number {
    const decimalsMap: Record<string, number> = {
      'ETH': 18,
      'WETH': 18,
      'USDC': 6,
      'USDT': 6,
      'DAI': 18,
      'WBTC': 8,
      'PRIME': 18,
      'cbETH': 18
    };

    return decimalsMap[symbol] || 18;
  }

  /**
   * Get network name by chain ID
   */
  private getNetworkName(chainId: number): string {
    const names: Record<number, string> = {
      1: 'Ethereum Mainnet',
      8453: 'Base Mainnet',
      84531: 'Base Goerli Testnet',
      5: 'Goerli Testnet'
    };

    return names[chainId] || `Chain ${chainId}`;
  }

  /**
   * Estimate gas for a transaction
   */
  async estimateGas(to: string, data: string, value?: string): Promise<bigint> {
    try {
      const gasEstimate = await this.provider.estimateGas({
        to,
        data,
        value: value ? ethers.parseEther(value) : undefined,
        from: this.wallet.address
      });

      // Add 20% buffer
      return gasEstimate * BigInt(120) / BigInt(100);

    } catch (error) {
      logger.error('Gas estimation failed:', error);
      // Return default gas limit
      return BigInt(350000);
    }
  }

  /**
   * Get current gas prices
   */
  async getGasPrices(): Promise<{ slow: string; standard: string; fast: string }> {
    try {
      const feeData = await this.provider.getFeeData();
      const baseGasPrice = feeData.gasPrice || BigInt(0);

      return {
        slow: ethers.formatUnits(baseGasPrice * BigInt(80) / BigInt(100), 'gwei'),
        standard: ethers.formatUnits(baseGasPrice, 'gwei'),
        fast: ethers.formatUnits(baseGasPrice * BigInt(150) / BigInt(100), 'gwei')
      };

    } catch (error) {
      logger.error('Failed to get gas prices:', error);
      return { slow: '0', standard: '0', fast: '0' };
    }
  }
}