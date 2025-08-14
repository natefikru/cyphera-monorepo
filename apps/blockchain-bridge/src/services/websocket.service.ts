/**
 * WebSocket service for real-time communication
 */
import WebSocket from 'ws';
import { WSMessage, WSSubscription, TransactionStatus } from '../types';
import { logger } from '../utils/logger';

interface WebSocketClient {
  ws: WebSocket;
  subscriptions: WSSubscription[];
  id: string;
}

interface ServiceDependencies {
  priceFeedService: any;
  transactionService: any;
}

export class WebSocketService {
  private clients: Map<string, WebSocketClient> = new Map();
  private server: WebSocket.Server | null = null;
  private services: ServiceDependencies | null = null;
  private pingInterval: NodeJS.Timeout | null = null;

  initialize(server: WebSocket.Server, services: ServiceDependencies): void {
    this.server = server;
    this.services = services;

    this.server.on('connection', (ws: WebSocket, request) => {
      this.handleConnection(ws, request);
    });

    this.startPingPong();
    this.startPriceStreaming();

    logger.info('WebSocket service initialized');
  }

  private handleConnection(ws: WebSocket, request: any): void {
    const clientId = this.generateClientId();
    const client: WebSocketClient = {
      ws,
      subscriptions: [],
      id: clientId
    };

    this.clients.set(clientId, client);

    logger.info(`New WebSocket client connected: ${clientId}`, {
      origin: request.headers.origin,
      userAgent: request.headers['user-agent']
    });

    // Handle client messages
    ws.on('message', (data: Buffer) => {
      try {
        const message: WSMessage = JSON.parse(data.toString());
        this.handleMessage(client, message);
      } catch (error) {
        logger.error(`Invalid WebSocket message from ${clientId}:`, error);
        this.sendError(client, 'Invalid message format');
      }
    });

    // Handle client disconnect
    ws.on('close', (code: number, reason: Buffer) => {
      logger.info(`WebSocket client disconnected: ${clientId}`, {
        code,
        reason: reason.toString()
      });
      this.clients.delete(clientId);
    });

    // Handle errors
    ws.on('error', (error: Error) => {
      logger.error(`WebSocket error for client ${clientId}:`, error);
      this.clients.delete(clientId);
    });

    // Send welcome message
    this.sendMessage(client, {
      type: 'connected' as any,
      data: {
        clientId,
        timestamp: Date.now(),
        message: 'Connected to Cyphera Blockchain Bridge'
      }
    });
  }

  private handleMessage(client: WebSocketClient, message: WSMessage): void {
    logger.debug(`WebSocket message from ${client.id}:`, message);

    switch (message.type) {
      case 'subscribe':
        this.handleSubscription(client, message.data);
        break;

      case 'unsubscribe':
        this.handleUnsubscription(client, message.data);
        break;

      default:
        this.sendError(client, `Unknown message type: ${message.type}`);
        break;
    }
  }

  private handleSubscription(client: WebSocketClient, subscriptionData: any): void {
    try {
      const subscription: WSSubscription = subscriptionData;

      // Validate subscription
      if (!subscription.type) {
        throw new Error('Subscription type is required');
      }

      // Add to client subscriptions
      client.subscriptions.push(subscription);

      logger.info(`Client ${client.id} subscribed to ${subscription.type}`, subscription);

      // Send confirmation
      this.sendMessage(client, {
        type: 'subscribed' as any,
        data: {
          subscription,
          message: `Subscribed to ${subscription.type}`
        }
      });

      // Send initial data based on subscription type
      this.sendInitialData(client, subscription);

    } catch (error: any) {
      logger.error(`Subscription error for client ${client.id}:`, error);
      this.sendError(client, error.message);
    }
  }

  private handleUnsubscription(client: WebSocketClient, unsubscribeData: any): void {
    try {
      const { type, symbols, addresses } = unsubscribeData;

      // Remove matching subscriptions
      client.subscriptions = client.subscriptions.filter(sub => {
        if (sub.type !== type) return true;
        
        if (symbols && JSON.stringify(sub.symbols) === JSON.stringify(symbols)) {
          return false;
        }
        
        if (addresses && JSON.stringify(sub.addresses) === JSON.stringify(addresses)) {
          return false;
        }
        
        return true;
      });

      logger.info(`Client ${client.id} unsubscribed from ${type}`);

      this.sendMessage(client, {
        type: 'unsubscribed' as any,
        data: {
          type,
          message: `Unsubscribed from ${type}`
        }
      });

    } catch (error: any) {
      logger.error(`Unsubscription error for client ${client.id}:`, error);
      this.sendError(client, error.message);
    }
  }

  private sendInitialData(client: WebSocketClient, subscription: WSSubscription): void {
    if (!this.services) return;

    switch (subscription.type) {
      case 'prices':
        if (subscription.symbols) {
          const prices = this.services.priceFeedService.getPriceStream(subscription.symbols);
          this.sendMessage(client, {
            type: 'price',
            data: { prices }
          });
        }
        break;

      case 'transactions':
        if (subscription.addresses) {
          // Send recent transaction data for specified addresses
          const pendingTxs = this.services.transactionService.getPendingTransactions();
          this.sendMessage(client, {
            type: 'transaction',
            data: { transactions: pendingTxs }
          });
        }
        break;

      case 'blocks':
        // Send latest block data
        this.services.transactionService.getNetworkInfo().then((networkInfo: any) => {
          this.sendMessage(client, {
            type: 'block' as any,
            data: { blockNumber: networkInfo.blockNumber }
          });
        }).catch((error: any) => {
          logger.error('Failed to send initial block data:', error);
        });
        break;
    }
  }

  private sendMessage(client: WebSocketClient, message: WSMessage): void {
    if (client.ws.readyState === WebSocket.OPEN) {
      try {
        client.ws.send(JSON.stringify(message));
      } catch (error) {
        logger.error(`Failed to send message to client ${client.id}:`, error);
      }
    }
  }

  private sendError(client: WebSocketClient, error: string): void {
    this.sendMessage(client, {
      type: 'error',
      data: { error, timestamp: Date.now() }
    });
  }

  // private broadcast(message: WSMessage, filter?: (client: WebSocketClient) => boolean): void {
  //   for (const client of this.clients.values()) {
  //     if (!filter || filter(client)) {
  //       this.sendMessage(client, message);
  //     }
  //   }
  // }

  private generateClientId(): string {
    return `client_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  private startPingPong(): void {
    this.pingInterval = setInterval(() => {
      for (const client of this.clients.values()) {
        if (client.ws.readyState === WebSocket.OPEN) {
          client.ws.ping();
        } else {
          this.clients.delete(client.id);
        }
      }
    }, 30000); // Ping every 30 seconds

    logger.info('Started WebSocket ping/pong');
  }

  private startPriceStreaming(): void {
    if (!this.services) return;

    // Stream price updates every 5 seconds
    setInterval(() => {
      try {
        const priceClients = Array.from(this.clients.values()).filter(client =>
          client.subscriptions.some(sub => sub.type === 'prices')
        );

        if (priceClients.length === 0) return;

        // Get all unique symbols from subscriptions
        const allSymbols = new Set<string>();
        priceClients.forEach(client => {
          client.subscriptions.forEach(sub => {
            if (sub.type === 'prices' && sub.symbols) {
              sub.symbols.forEach(symbol => allSymbols.add(symbol));
            }
          });
        });

        if (allSymbols.size === 0) return;

        const prices = this.services!.priceFeedService.getPriceStream(Array.from(allSymbols));

        // Send prices to subscribed clients
        priceClients.forEach(client => {
          const clientSymbols = new Set<string>();
          client.subscriptions.forEach(sub => {
            if (sub.type === 'prices' && sub.symbols) {
              sub.symbols.forEach(symbol => clientSymbols.add(symbol));
            }
          });

          const filteredPrices = prices.filter((price: any) =>
            clientSymbols.has(price.symbol) || 
            clientSymbols.has(price.symbol.split('/')[0]) ||
            clientSymbols.has(price.symbol.split('/')[1])
          );

          if (filteredPrices.length > 0) {
            this.sendMessage(client, {
              type: 'price',
              data: { prices: filteredPrices }
            });
          }
        });

      } catch (error) {
        logger.error('Price streaming error:', error);
      }
    }, 5000); // Every 5 seconds
  }

  /**
   * Notify clients about transaction updates
   */
  notifyTransactionUpdate(txStatus: TransactionStatus): void {
    const transactionClients = Array.from(this.clients.values()).filter(client =>
      client.subscriptions.some(sub => sub.type === 'transactions')
    );

    if (transactionClients.length === 0) return;

    const message: WSMessage = {
      type: 'transaction',
      data: { transaction: txStatus }
    };

    transactionClients.forEach(client => {
      this.sendMessage(client, message);
    });

    logger.debug(`Notified ${transactionClients.length} clients about transaction update`);
  }

  /**
   * Get connected clients count
   */
  getClientCount(): number {
    return this.clients.size;
  }

  /**
   * Get client statistics
   */
  getStats(): any {
    const subscriptionTypes = new Map<string, number>();
    
    for (const client of this.clients.values()) {
      for (const sub of client.subscriptions) {
        const count = subscriptionTypes.get(sub.type) || 0;
        subscriptionTypes.set(sub.type, count + 1);
      }
    }

    return {
      totalClients: this.clients.size,
      subscriptions: Object.fromEntries(subscriptionTypes)
    };
  }

  /**
   * Cleanup WebSocket service
   */
  cleanup(): void {
    if (this.pingInterval) {
      clearInterval(this.pingInterval);
      this.pingInterval = null;
    }

    // Close all client connections
    for (const client of this.clients.values()) {
      client.ws.close(1001, 'Server shutting down');
    }

    this.clients.clear();
    logger.info('WebSocket service cleaned up');
  }
}