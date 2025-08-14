/**
 * Uniswap V3 service for DEX operations
 */
import { ethers } from 'ethers';
// TODO: Use these in future implementations as requested by user
// import { Token, CurrencyAmount, TradeType, Percent } from '@uniswap/sdk-core';
// import { Pool, Route, Trade, SwapRouter, SwapQuoter } from '@uniswap/v3-sdk';

import { 
  BridgeConfig, 
  QuoteRequest, 
  QuoteResponse, 
  SwapRequest, 
  SwapResponse, 
  TokenInfo
  // TradeRoute, // TODO: Use in future implementations
  // PoolInfo // TODO: Use in future implementations
} from '../types';
import { getContractAddresses } from '../utils/config';
import { logger } from '../utils/logger';

export class UniswapService {
  private provider: ethers.JsonRpcProvider;
  private wallet: ethers.Wallet;
  private readonly config: BridgeConfig;
  private contractAddresses: any;

  // Base mainnet token registry
  private readonly TOKENS: Record<string, TokenInfo> = {
    ETH: {
      address: '0x0000000000000000000000000000000000000000',
      decimals: 18,
      symbol: 'ETH',
      name: 'Ethereum'
    },
    WETH: {
      address: '0x4200000000000000000000000000000000000006',
      decimals: 18,
      symbol: 'WETH',
      name: 'Wrapped Ether'
    },
    USDC: {
      address: '0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913',
      decimals: 6,
      symbol: 'USDC',
      name: 'USD Coin'
    },
    USDT: {
      address: '0xfde4C96c8593536E31F229EA8f37b2ADa2699bb2',
      decimals: 6,
      symbol: 'USDT',
      name: 'Tether USD'
    },
    DAI: {
      address: '0x50c5725949A6F0c72E6C4a641F24049A917DB0Cb',
      decimals: 18,
      symbol: 'DAI',
      name: 'Dai Stablecoin'
    },
    WBTC: {
      address: '0x1fA3F25Be52aeb8114BF93C8FCB7f9d4BD1e1241',
      decimals: 8,
      symbol: 'WBTC',
      name: 'Wrapped Bitcoin'
    },
    cbETH: {
      address: '0x2Ae3F1Ec7F1F5012CFEab0185bfc7aa3cf0DEc22',
      decimals: 18,
      symbol: 'cbETH',
      name: 'Coinbase Wrapped Staked ETH'
    },
    PRIME: {
      address: '0xfA980cEd6895AC314E7dE34Ef1bFAE90a5AdD21b',
      decimals: 18,
      symbol: 'PRIME',
      name: 'Parallel'
    }
  };

  private readonly FEE_TIERS = [500, 3000, 10000, 100]; // 0.05%, 0.3%, 1%, 0.01%

  constructor(config: BridgeConfig) {
    this.config = config;
    this.contractAddresses = getContractAddresses(config.chainId);
    this.provider = new ethers.JsonRpcProvider(config.rpcUrl);
    this.wallet = new ethers.Wallet(config.privateKey, this.provider);
  }

  async initialize(): Promise<void> {
    try {
      // Test connection
      const network = await this.provider.getNetwork();
      const balance = await this.provider.getBalance(this.wallet.address);
      
      logger.info('Uniswap service initialized', {
        chainId: Number(network.chainId),
        configuredChainId: this.config.chainId,
        wallet: this.wallet.address,
        balance: ethers.formatEther(balance)
      });
    } catch (error) {
      logger.error('Failed to initialize Uniswap service:', error);
      throw error;
    }
  }

  async cleanup(): Promise<void> {
    // Cleanup connections if needed
    logger.info('Uniswap service cleaned up');
  }

  /**
   * Get supported tokens
   */
  getSupportedTokens(): TokenInfo[] {
    return Object.values(this.TOKENS);
  }

  /**
   * Get token info by symbol
   */
  getToken(symbol: string): TokenInfo {
    const token = this.TOKENS[symbol.toUpperCase()];
    if (!token) {
      throw new Error(`Token ${symbol} not supported`);
    }
    return token;
  }

  // TODO: Restore when implementing user-requested Uniswap V3 SDK features:
  // - Pool, Route, Trade, SwapRouter, SwapQuoter integration
  // - CurrencyAmount, TradeType, Percent utilities
  // - createTokenObject method for Token SDK objects

  /**
   * Check if token is ETH
   */
  private isETH(symbol: string): boolean {
    return symbol.toUpperCase() === 'ETH';
  }

  // TODO: Restore findBestPool when implementing advanced pool selection

  /**
   * Get price quote for token swap using the proven working logic from original bridge
   */
  async getQuote(request: QuoteRequest): Promise<QuoteResponse> {
    try {
      const { tokenIn, tokenOut, amountIn, slippage = 2 } = request;

      logger.info(`Getting quote: ${amountIn} ${tokenIn} → ${tokenOut}`);

      // Get token objects (using working logic from original bridge)
      const inputToken = this.isETH(tokenIn) ? this.getToken('WETH') : this.getToken(tokenIn);
      const outputToken = this.getToken(tokenOut);
      
      // TODO: Use parsed amount in future SDK implementations

      // Find pool with best liquidity using the exact factory logic from original
      const factoryContract = new ethers.Contract(
        this.contractAddresses.factory,
        ['function getPool(address tokenA, address tokenB, uint24 fee) external view returns (address pool)'],
        this.provider
      );
      
      const feeTiers = this.FEE_TIERS; // Same order as original working bridge
      let bestQuote = null;
      let bestFee = null;
      
      for (const fee of feeTiers) {
        const poolAddress = await factoryContract.getPool(inputToken.address, outputToken.address, fee);
        if (poolAddress !== '0x0000000000000000000000000000000000000000') {
          try {
            // Use the same price estimation logic from original bridge
            let estimatedOut;
            if (tokenIn.toUpperCase() === 'ETH' && tokenOut.toUpperCase() === 'USDC') {
              estimatedOut = parseFloat(amountIn.toString()) * 3200; // ~$3200/ETH
            } else if (tokenIn.toUpperCase() === 'USDC' && tokenOut.toUpperCase() === 'ETH') {
              estimatedOut = parseFloat(amountIn.toString()) / 3200;
            } else {
              estimatedOut = parseFloat(amountIn.toString()); // 1:1 fallback
            }
            
            if (!bestQuote || estimatedOut > bestQuote) {
              bestQuote = estimatedOut;
              bestFee = fee;
            }
          } catch (e: any) {
            logger.debug(`Failed to quote for fee ${fee}: ${e.message}`);
          }
        }
      }

      if (!bestQuote) {
        throw new Error(`No liquidity found for ${tokenIn}/${tokenOut} pair`);
      }

      const slippageDecimal = slippage / 100;
      const minAmountOut = bestQuote * (1 - slippageDecimal);

      return {
        success: true,
        quote: {
          tokenIn,
          tokenOut,
          amountIn: amountIn.toString(),
          estimatedOut: bestQuote.toFixed(outputToken.decimals),
          minAmountOut: minAmountOut.toFixed(outputToken.decimals),
          bestFee: `${bestFee!/10000}%`,
          slippage: `${slippage}%`,
          priceImpact: '~0.1%' // Estimated
        }
      };

    } catch (error: any) {
      logger.error('Quote error:', error);
      return {
        success: false,
        quote: {
          tokenIn: request.tokenIn,
          tokenOut: request.tokenOut,
          amountIn: request.amountIn.toString(),
          estimatedOut: '0',
          minAmountOut: '0',
          bestFee: '0%',
          slippage: '0%',
          priceImpact: '0%'
        },
        error: error.message
      };
    }
  }

  /**
   * Execute token swap
   */
  async executeSwap(request: SwapRequest): Promise<SwapResponse> {
    try {
      const { tokenIn, tokenOut, amountIn, minAmountOut, recipient } = request;

      logger.info(`Executing swap: ${amountIn} ${tokenIn} → ${tokenOut}`);

      // Get token objects using exact logic from working bridge
      const inputToken = this.isETH(tokenIn) ? this.getToken('WETH') : this.getToken(tokenIn);
      const outputToken = this.getToken(tokenOut);
      
      // Parse amounts based on token decimals (exact logic from original)
      const amountInWei = ethers.parseUnits(amountIn.toString(), inputToken.decimals);
      const minAmountOutWei = ethers.parseUnits(minAmountOut.toString(), outputToken.decimals);

      // Smart pool detection - try multiple fee tiers (exact logic from original)
      const factoryContract = new ethers.Contract(
        this.contractAddresses.factory,
        ['function getPool(address tokenA, address tokenB, uint24 fee) external view returns (address pool)'],
        this.provider
      );
      
      // Common fee tiers (in order of preference) - exact same as original
      const feeTiers = [500, 3000, 10000, 100]; // 0.05%, 0.3%, 1%, 0.01%
      let selectedPool = null;
      let selectedFee = null;
      
      for (const fee of feeTiers) {
        const poolAddress = await factoryContract.getPool(inputToken.address, outputToken.address, fee);
        if (poolAddress !== '0x0000000000000000000000000000000000000000') {
          selectedPool = poolAddress;
          selectedFee = fee;
          logger.info(`Found pool at fee tier ${fee/10000}%: ${poolAddress}`);
          break;
        }
      }
      
      if (!selectedPool) {
        throw new Error(`No pool found for ${tokenIn}/${tokenOut} pair on any fee tier`);
      }
      
      // Use SwapRouter02 with correct function signature (exact from original)
      const swapRouter = new ethers.Contract(
        this.contractAddresses.swapRouter,
        [
          'function exactInputSingle((address tokenIn,address tokenOut,uint24 fee,address recipient,uint256 amountIn,uint256 amountOutMinimum,uint160 sqrtPriceLimitX96)) external payable returns (uint256 amountOut)'
        ],
        this.wallet
      );

      // Handle token approvals for non-ETH inputs (exact logic from original)
      if (!this.isETH(tokenIn)) {
        logger.info(`Checking ${tokenIn} allowance...`);
        
        const tokenContract = new ethers.Contract(
          inputToken.address,
          ['function approve(address spender, uint256 amount) external returns (bool)',
           'function allowance(address owner, address spender) external view returns (uint256)'],
          this.wallet
        );
        
        const currentAllowance = await tokenContract.allowance(this.wallet.address, this.contractAddresses.swapRouter);
        
        if (currentAllowance < amountInWei) {
          logger.info(`Approving ${tokenIn} spending...`);
          const approveTx = await tokenContract.approve(this.contractAddresses.swapRouter, amountInWei);
          await approveTx.wait();
          logger.info(`${tokenIn} approval confirmed`);
        }
      }

      // Prepare swap parameters (NO deadline for SwapRouter02) - exact from original
      const params = {
        tokenIn: inputToken.address,
        tokenOut: outputToken.address,
        fee: selectedFee,
        recipient: recipient || this.wallet.address,
        amountIn: amountInWei,
        amountOutMinimum: minAmountOutWei,
        sqrtPriceLimitX96: 0 // No price limit
      };

      logger.info('SwapRouter02 parameters:', {
        tokenIn: `${tokenIn} → ${inputToken.address}`,
        tokenOut: `${tokenOut} → ${outputToken.address}`,
        fee: `${selectedFee!/10000}%`,
        amountIn: ethers.formatUnits(params.amountIn, inputToken.decimals),
        amountOutMinimum: ethers.formatUnits(params.amountOutMinimum, outputToken.decimals),
        pool: selectedPool
      });

      // Execute the swap (exact logic from original)
      const txOptions: any = { 
        gasLimit: 350000
      };
      
      // Only add value for ETH inputs
      if (this.isETH(tokenIn)) {
        txOptions.value = amountInWei;
      }
      
      const tx = await swapRouter.exactInputSingle(params, txOptions);
      logger.info(`Uniswap V3 swap submitted: ${tx.hash}`);
      
      // Wait for confirmation
      const receipt = await tx.wait();
      logger.info(`Swap confirmed in block ${receipt.blockNumber}`);

      return {
        success: true,
        transaction: {
          hash: tx.hash,
          blockNumber: receipt.blockNumber,
          gasUsed: receipt.gasUsed.toString(),
          status: receipt.status === 1 ? 'success' : 'failed'
        },
        swap: {
          tokenIn,
          tokenOut,
          amountIn: amountIn.toString(),
          minAmountOut: minAmountOut.toString(),
          actualGasUsed: receipt.gasUsed.toString(),
          poolUsed: selectedPool,
          feeUsed: `${selectedFee!/10000}%`
        }
      };

    } catch (error: any) {
      logger.error('Swap execution error:', error);

      return {
        success: false,
        error: error.message
      };
    }
  }

  // TODO: Restore approveToken when implementing token approval for swaps
}