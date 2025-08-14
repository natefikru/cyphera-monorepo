/**
 * API router with all endpoints
 */
import { Router, Request, Response } from 'express';
import { QuoteRequest, SwapRequest } from '../types';
import { logger } from '../utils/logger';

interface Services {
  uniswapService: any;
  priceFeedService: any;
  transactionService: any;
  healthService: any;
}

export function createApiRouter(services: Services): Router {
  const router = Router();

  // Health check endpoint
  router.get('/health', async (_req: Request, res: Response) => {
    try {
      const health = await services.healthService.checkHealth();
      const statusCode = health.status === 'healthy' ? 200 : 
                        health.status === 'degraded' ? 200 : 503;
      
      return res.status(statusCode).json(health);
    } catch (error: any) {
      logger.error('Health check error:', error);
      return res.status(503).json({
        status: 'unhealthy',
        service: 'cyphera-blockchain-bridge',
        error: error.message,
        timestamp: Date.now()
      });
    }
  });

  // Get supported tokens
  router.get('/tokens', (_req: Request, res: Response) => {
    try {
      const tokens = services.uniswapService.getSupportedTokens();
      return res.json({
        success: true,
        tokens: tokens.map((token: any) => ({
          symbol: token.symbol,
          name: token.name,
          address: token.address,
          decimals: token.decimals
        }))
      });
    } catch (error: any) {
      logger.error('Get tokens error:', error);
      return res.status(500).json({
        success: false,
        error: 'Failed to get supported tokens',
        details: error.message
      });
    }
  });

  // Get price quote
  router.post('/quote', async (req: Request, res: Response) => {
    try {
      const quoteRequest: QuoteRequest = req.body;
      
      // Validate request
      if (!quoteRequest.tokenIn || !quoteRequest.tokenOut || !quoteRequest.amountIn) {
        return res.status(400).json({
          success: false,
          error: 'Missing required fields: tokenIn, tokenOut, amountIn'
        });
      }

      logger.info(`Quote request: ${quoteRequest.amountIn} ${quoteRequest.tokenIn} → ${quoteRequest.tokenOut}`);
      
      const quote = await services.uniswapService.getQuote(quoteRequest);
      return res.json(quote);

    } catch (error: any) {
      logger.error('Quote error:', error);
      return res.status(500).json({
        success: false,
        error: 'Failed to get quote',
        details: error.message
      });
    }
  });

  // Execute swap
  router.post('/swap', async (req: Request, res: Response) => {
    try {
      const swapRequest: SwapRequest = req.body;
      
      // Validate request
      if (!swapRequest.tokenIn || !swapRequest.tokenOut || 
          !swapRequest.amountIn || !swapRequest.minAmountOut) {
        return res.status(400).json({
          success: false,
          error: 'Missing required fields: tokenIn, tokenOut, amountIn, minAmountOut'
        });
      }

      logger.info(`Swap request: ${swapRequest.amountIn} ${swapRequest.tokenIn} → ${swapRequest.tokenOut}`);
      
      const result = await services.uniswapService.executeSwap(swapRequest);
      
      // Track transaction if successful
      if (result.success && result.transaction) {
        services.transactionService.trackTransaction(result.transaction.hash);
      }
      
      return res.json(result);

    } catch (error: any) {
      logger.error('Swap error:', error);
      return res.status(500).json({
        success: false,
        error: 'Failed to execute swap',
        details: error.message
      });
    }
  });

  // Legacy ETH to USDC quote endpoint (for backward compatibility)
  router.post('/quote/eth-to-usdc', async (req: Request, res: Response) => {
    try {
      const { ethAmount } = req.body;
      
      if (!ethAmount) {
        return res.status(400).json({ error: 'ethAmount is required' });
      }

      const quote = await services.uniswapService.getQuote({
        tokenIn: 'ETH',
        tokenOut: 'USDC',
        amountIn: ethAmount
      });

      // Convert to legacy format
      if (quote.success) {
        return res.json({
          success: true,
          quote: {
            ethAmount: ethAmount,
            estimatedUSDC: quote.quote.estimatedOut,
            minUSDC: quote.quote.minAmountOut,
            poolFee: quote.quote.bestFee,
            slippage: quote.quote.slippage
          }
        });
      } else {
        return res.status(500).json({
          error: 'Failed to get quote',
          details: quote.error
        });
      }

    } catch (error: any) {
      logger.error('Legacy ETH-USDC quote error:', error);
      return res.status(500).json({ 
        error: 'Failed to get quote', 
        details: error.message 
      });
    }
  });

  // Wrap ETH to WETH endpoint
  router.post('/wrap-eth', async (req: Request, res: Response) => {
    try {
      const { ethAmount } = req.body;
      
      if (!ethAmount) {
        return res.status(400).json({ error: 'ethAmount is required' });
      }

      const result = await services.uniswapService.executeSwap({
        tokenIn: 'ETH',
        tokenOut: 'WETH',
        amountIn: ethAmount,
        minAmountOut: ethAmount // 1:1 for wrapping
      });

      if (result.success) {
        // Track transaction
        if (result.transaction) {
          services.transactionService.trackTransaction(result.transaction.hash);
        }

        // Convert to legacy format
        return res.json({
          success: true,
          transaction: result.transaction,
          wrap: {
            ethAmount: ethAmount,
            wethReceived: ethAmount,
            note: 'ETH successfully wrapped to WETH'
          }
        });
      } else {
        return res.status(500).json({
          error: 'WETH wrap failed',
          details: result.error
        });
      }

    } catch (error: any) {
      logger.error('WETH wrap error:', error);
      return res.status(500).json({ 
        error: 'WETH wrap failed', 
        details: error.message 
      });
    }
  });

  // Get transaction status
  router.get('/tx/:hash', async (req: Request, res: Response) => {
    try {
      const { hash } = req.params;
      
      if (!hash || !/^0x[a-fA-F0-9]{64}$/.test(hash)) {
        return res.status(400).json({ 
          error: 'Invalid transaction hash format' 
        });
      }

      const txStatus = await services.transactionService.getTransactionStatus(hash);
      
      // Convert to legacy format
      return res.json({
        success: true,
        transaction: {
          hash: txStatus.hash,
          status: txStatus.status === 'confirmed' ? 'success' : txStatus.status,
          blockNumber: txStatus.blockNumber,
          gasUsed: txStatus.gasUsed,
          gasPrice: txStatus.gasPrice,
          value: txStatus.value,
          logs: txStatus.logs ? txStatus.logs.length : 0,
          logsData: txStatus.logs?.map((log: any) => ({
            address: log.address,
            topics: log.topics,
            data: log.data
          }))
        }
      });

    } catch (error: any) {
      logger.error('Transaction status error:', error);
      return res.status(500).json({ 
        error: 'Failed to check transaction', 
        details: error.message 
      });
    }
  });

  // Get wallet balances
  router.get('/balances', async (_req: Request, res: Response) => {
    try {
      const balances = await services.transactionService.getBalances();
      
      // Convert to legacy format
      const balanceMap: any = { wallet: balances[0]?.address || 'unknown' };
      balances.forEach((balance: any) => {
        balanceMap[balance.symbol.toLowerCase()] = balance.balance;
      });

      return res.json({
        success: true,
        balances: balanceMap
      });

    } catch (error: any) {
      logger.error('Get balances error:', error);
      return res.status(500).json({ 
        error: 'Failed to get balances', 
        details: error.message 
      });
    }
  });

  // Get network information
  router.get('/network', async (_req: Request, res: Response) => {
    try {
      const networkInfo = await services.transactionService.getNetworkInfo();
      return res.json({
        success: true,
        network: networkInfo
      });
    } catch (error: any) {
      logger.error('Get network info error:', error);
      return res.status(500).json({
        success: false,
        error: 'Failed to get network information',
        details: error.message
      });
    }
  });

  // Get gas prices
  router.get('/gas-prices', async (_req: Request, res: Response) => {
    try {
      const gasPrices = await services.transactionService.getGasPrices();
      return res.json({
        success: true,
        gasPrices
      });
    } catch (error: any) {
      logger.error('Get gas prices error:', error);
      return res.status(500).json({
        success: false,
        error: 'Failed to get gas prices',
        details: error.message
      });
    }
  });

  // Get current prices
  router.get('/prices', async (_req: Request, res: Response) => {
    try {
      const prices = services.priceFeedService.getAllPrices();
      return res.json({
        success: true,
        prices
      });
    } catch (error: any) {
      logger.error('Get prices error:', error);
      return res.status(500).json({
        success: false,
        error: 'Failed to get current prices',
        details: error.message
      });
    }
  });

  // Get specific price
  router.get('/price/:tokenA/:tokenB', async (req: Request, res: Response) => {
    try {
      const { tokenA, tokenB } = req.params;
      const price = await services.priceFeedService.getPrice(tokenA, tokenB);
      
      return res.json({
        success: true,
        pair: `${tokenA}/${tokenB}`,
        price,
        timestamp: Date.now()
      });
    } catch (error: any) {
      logger.error('Get price error:', error);
      return res.status(500).json({
        success: false,
        error: 'Failed to get price',
        details: error.message
      });
    }
  });

  // Get service statistics
  router.get('/stats', (_req: Request, res: Response) => {
    try {
      return res.json({
        success: true,
        stats: {
          service: 'cyphera-blockchain-bridge',
          uptime: process.uptime(),
          memory: process.memoryUsage(),
          timestamp: Date.now()
        }
      });
    } catch (error: any) {
      logger.error('Get stats error:', error);
      return res.status(500).json({
        success: false,
        error: 'Failed to get statistics',
        details: error.message
      });
    }
  });

  return router;
}