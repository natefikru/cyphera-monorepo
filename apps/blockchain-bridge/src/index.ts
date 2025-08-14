/**
 * Main entry point for the Cyphera Blockchain Bridge Service
 */
import express, { Request, Response, NextFunction } from 'express';
import cors from 'cors';
import helmet from 'helmet';
import morgan from 'morgan';
import WebSocket from 'ws';
import { createServer } from 'http';
import dotenv from 'dotenv';

import { BridgeConfig } from './types';
import { UniswapService } from './services/uniswap.service';
import { PriceFeedService } from './services/price-feed.service';
import { TransactionService } from './services/transaction.service';
import { HealthService } from './services/health.service';
import { WebSocketService } from './services/websocket.service';
import { createApiRouter } from './api';
import { logger } from './utils/logger';
import { validateConfig } from './utils/config';

dotenv.config();

class BlockchainBridge {
  private app: express.Application;
  private server: any;
  private wsServer: WebSocket.Server | null = null;
  private config: BridgeConfig;

  // Core services
  private uniswapService!: UniswapService;
  private priceFeedService!: PriceFeedService;
  private transactionService!: TransactionService;
  private healthService!: HealthService;
  private wsService!: WebSocketService;

  constructor() {
    this.config = validateConfig();
    this.app = express();
    this.initializeServices();
    this.setupMiddleware();
    this.setupRoutes();
    this.setupWebSocket();
  }

  private initializeServices(): void {
    this.uniswapService = new UniswapService(this.config);
    this.priceFeedService = new PriceFeedService(this.config);
    this.transactionService = new TransactionService(this.config);
    this.healthService = new HealthService(this.config, {
      uniswap: this.uniswapService,
      priceFeed: this.priceFeedService,
      transaction: this.transactionService
    });
    this.wsService = new WebSocketService();
  }

  private setupMiddleware(): void {
    // Security middleware
    this.app.use(helmet());
    
    // CORS configuration
    this.app.use(cors({
      origin: this.config.corsOrigins === '*' ? true : this.config.corsOrigins.split(','),
      credentials: true
    }));

    // Request parsing
    this.app.use(express.json());
    this.app.use(express.urlencoded({ extended: true }));

    // Request logging
    if (process.env.NODE_ENV !== 'test') {
      this.app.use(morgan('combined'));
    }
  }

  private setupRoutes(): void {
    // Create API router with all services
    const apiRouter = createApiRouter({
      uniswapService: this.uniswapService,
      priceFeedService: this.priceFeedService,
      transactionService: this.transactionService,
      healthService: this.healthService
    });

    // Mount API routes
    this.app.use('/', apiRouter);

    // Global error handler
    this.app.use((error: any, _req: Request, res: Response, _next: NextFunction) => {
      logger.error('Unhandled error:', error);
      res.status(500).json({
        success: false,
        error: 'Internal server error',
        message: process.env.NODE_ENV === 'development' ? error.message : 'Something went wrong'
      });
    });
  }

  private setupWebSocket(): void {
    if (this.config.wsPort) {
      // Create HTTP server for WebSocket
      const httpServer = createServer();
      this.wsServer = new WebSocket.Server({ server: httpServer });

      this.wsService.initialize(this.wsServer, {
        priceFeedService: this.priceFeedService,
        transactionService: this.transactionService
      });

      httpServer.listen(this.config.wsPort, () => {
        logger.info(`WebSocket server listening on port ${this.config.wsPort}`);
      });
    }
  }

  public async start(): Promise<void> {
    try {
      // Initialize all services
      await this.uniswapService.initialize();
      await this.priceFeedService.initialize();
      await this.transactionService.initialize();
      
      // Start HTTP server
      this.server = this.app.listen(this.config.port, () => {
        logger.info(`🚀 Cyphera Blockchain Bridge started on port ${this.config.port}`);
        logger.info(`🔗 Chain ID: ${this.config.chainId}`);
        logger.info(`📍 Health: http://localhost:${this.config.port}/health`);
        logger.info(`🪙 Tokens: http://localhost:${this.config.port}/tokens`);
        logger.info(`📊 Quote: POST http://localhost:${this.config.port}/quote`);
        logger.info(`🔄 Swap: POST http://localhost:${this.config.port}/swap`);
        
        if (this.config.wsPort) {
          logger.info(`🔌 WebSocket: ws://localhost:${this.config.wsPort}`);
        }
      });

      // Graceful shutdown handlers
      process.on('SIGTERM', () => this.shutdown('SIGTERM'));
      process.on('SIGINT', () => this.shutdown('SIGINT'));

    } catch (error) {
      logger.error('Failed to start blockchain bridge:', error);
      throw error;
    }
  }

  private async shutdown(signal: string): Promise<void> {
    logger.info(`🛑 Received ${signal}, shutting down gracefully...`);

    try {
      // Close WebSocket server
      if (this.wsServer) {
        this.wsServer.close();
        logger.info('✅ WebSocket server closed');
      }

      // Close HTTP server
      if (this.server) {
        this.server.close(() => {
          logger.info('✅ HTTP server closed');
        });
      }

      // Cleanup services
      await this.uniswapService.cleanup();
      await this.priceFeedService.cleanup();
      await this.transactionService.cleanup();

      logger.info('✅ Blockchain bridge shutdown complete');
      process.exit(0);
    } catch (error) {
      logger.error('Error during shutdown:', error);
      process.exit(1);
    }
  }
}

// Start the service if this file is run directly
if (require.main === module) {
  const bridge = new BlockchainBridge();
  bridge.start().catch((error) => {
    logger.error('Failed to start blockchain bridge:', error);
    process.exit(1);
  });
}

export { BlockchainBridge };