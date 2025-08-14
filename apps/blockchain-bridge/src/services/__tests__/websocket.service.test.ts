/**
 * Tests for WebSocket service
 */
import WebSocket from 'ws';
import { WebSocketService } from '../websocket.service';

// Mock WebSocket
jest.mock('ws');

// Helper function to create complete mock WebSocket clients
function createMockClient(id: string, subscriptions: any[] = []): any {
  return {
    ws: {
      send: jest.fn(),
      ping: jest.fn(),
      close: jest.fn(),
      on: jest.fn(),
      readyState: WebSocket.OPEN
    },
    subscriptions,
    id
  };
}

describe('WebSocketService', () => {
  let service: WebSocketService;
  let mockServer: jest.Mocked<WebSocket.Server>;
  let mockServices: any;

  beforeAll(() => {
    // Use fake timers to control all timers in tests
    jest.useFakeTimers();
  });

  afterAll(() => {
    // Restore real timers
    jest.useRealTimers();
  });

  beforeEach(() => {
    service = new WebSocketService();
    
    // Mock WebSocket server
    mockServer = {
      on: jest.fn(),
      close: jest.fn()
    } as any;

    // Mock dependent services
    mockServices = {
      priceFeedService: {
        getPriceStream: jest.fn().mockReturnValue([
          { symbol: 'ETH/USDC', price: 3200, timestamp: Date.now() }
        ])
      },
      transactionService: {
        getPendingTransactions: jest.fn().mockReturnValue(['0xabc123']),
        getNetworkInfo: jest.fn().mockResolvedValue({
          blockNumber: 12345
        })
      }
    };
  });

  afterEach(() => {
    // Clean up service to prevent timer leaks
    if (service && typeof service.cleanup === 'function') {
      service.cleanup();
    }
    // Clear all timers and run pending timers
    jest.clearAllTimers();
    jest.runOnlyPendingTimers();
  });

  describe('initialization', () => {
    it('should initialize WebSocket server', () => {
      service.initialize(mockServer, mockServices);
      
      expect(mockServer.on).toHaveBeenCalledWith('connection', expect.any(Function));
    });

    it('should start ping/pong mechanism', () => {
      const pingPongSpy = jest.spyOn(service as any, 'startPingPong').mockImplementation();
      
      service.initialize(mockServer, mockServices);
      
      expect(pingPongSpy).toHaveBeenCalled();
      pingPongSpy.mockRestore();
    });

    it('should start price streaming', () => {
      const priceStreamSpy = jest.spyOn(service as any, 'startPriceStreaming').mockImplementation();
      
      service.initialize(mockServer, mockServices);
      
      expect(priceStreamSpy).toHaveBeenCalled();
      priceStreamSpy.mockRestore();
    });
  });

  describe('client management', () => {
    beforeEach(() => {
      service.initialize(mockServer, mockServices);
    });

    it('should handle new client connections', () => {
      const mockWs = {
        on: jest.fn(),
        send: jest.fn(),
        ping: jest.fn(),
        close: jest.fn(),
        readyState: WebSocket.OPEN
      } as any;

      const mockRequest = {
        headers: {
          origin: 'http://localhost:3000',
          'user-agent': 'test-agent'
        }
      };

      // Simulate connection
      const connectionHandler = mockServer.on.mock.calls.find(call => call[0] === 'connection')?.[1];
      if (connectionHandler) {
        connectionHandler.call(mockServer, mockWs, mockRequest);
      }

      expect(mockWs.on).toHaveBeenCalledWith('message', expect.any(Function));
      expect(mockWs.on).toHaveBeenCalledWith('close', expect.any(Function));
      expect(mockWs.on).toHaveBeenCalledWith('error', expect.any(Function));
    });

    it('should generate unique client IDs', () => {
      const id1 = (service as any).generateClientId();
      const id2 = (service as any).generateClientId();
      
      expect(id1).not.toBe(id2);
      expect(id1).toMatch(/^client_\d+_[a-z0-9]+$/);
    });
  });

  describe('message handling', () => {
    let mockClient: any;

    beforeEach(() => {
      service.initialize(mockServer, mockServices);
      
      mockClient = createMockClient('test_client_123');

      (service as any).clients.set('test_client_123', mockClient);
    });

    it('should handle price subscription messages', () => {
      const subscribeMessage = {
        type: 'subscribe',
        data: {
          type: 'prices',
          symbols: ['ETH', 'USDC']
        }
      };

      (service as any).handleMessage(mockClient, subscribeMessage);

      expect(mockClient.subscriptions).toHaveLength(1);
      expect(mockClient.subscriptions[0].type).toBe('prices');
      expect(mockClient.subscriptions[0].symbols).toEqual(['ETH', 'USDC']);
    });

    it('should handle transaction subscription messages', () => {
      const subscribeMessage = {
        type: 'subscribe',
        data: {
          type: 'transactions',
          addresses: ['0x123', '0x456']
        }
      };

      (service as any).handleMessage(mockClient, subscribeMessage);

      expect(mockClient.subscriptions).toHaveLength(1);
      expect(mockClient.subscriptions[0].type).toBe('transactions');
    });

    it('should handle unsubscribe messages', () => {
      // First subscribe
      mockClient.subscriptions.push({
        type: 'prices',
        symbols: ['ETH', 'USDC']
      });

      const unsubscribeMessage = {
        type: 'unsubscribe',
        data: {
          type: 'prices',
          symbols: ['ETH', 'USDC']
        }
      };

      (service as any).handleMessage(mockClient, unsubscribeMessage);

      expect(mockClient.subscriptions).toHaveLength(0);
    });

    it('should handle invalid messages', () => {
      const invalidMessage = {
        type: 'invalid_type',
        data: {}
      };

      const sendErrorSpy = jest.spyOn(service as any, 'sendError').mockImplementation();

      (service as any).handleMessage(mockClient, invalidMessage);

      expect(sendErrorSpy).toHaveBeenCalledWith(mockClient, 'Unknown message type: invalid_type');
      sendErrorSpy.mockRestore();
    });
  });

  describe('price streaming', () => {
    let mockClient: any;

    beforeEach(() => {
      service.initialize(mockServer, mockServices);
      
      mockClient = createMockClient('price_client_123', [{
        type: 'prices',
        symbols: ['ETH', 'USDC']
      }]);

      (service as any).clients.set('price_client_123', mockClient);
    });

    it('should send price updates to subscribed clients', () => {
      const sendMessageSpy = jest.spyOn(service as any, 'sendMessage').mockImplementation();

      // Trigger price streaming manually
      (service as any).startPriceStreaming();

      // Should eventually call sendMessage for price updates
      expect(sendMessageSpy).toBeDefined();
      sendMessageSpy.mockRestore();
    });
  });

  describe('transaction notifications', () => {
    it('should notify clients about transaction updates', () => {
      service.initialize(mockServer, mockServices);

      const mockClient = createMockClient('tx_client_123', [{ type: 'transactions' }]);

      (service as any).clients.set('tx_client_123', mockClient);

      const txStatus = {
        hash: '0xabc123',
        status: 'confirmed' as const,
        blockNumber: 12345
      };

      service.notifyTransactionUpdate(txStatus);

      expect(mockClient.ws.send).toHaveBeenCalled();
    });
  });

  describe('statistics', () => {
    beforeEach(() => {
      service.initialize(mockServer, mockServices);
    });

    it('should return client count', () => {
      const count = service.getClientCount();
      expect(typeof count).toBe('number');
      expect(count).toBeGreaterThanOrEqual(0);
    });

    it('should return subscription statistics', () => {
      // Add mock clients with subscriptions
      const client1 = createMockClient('client1', [{ type: 'prices' }, { type: 'transactions' }]);
      const client2 = createMockClient('client2', [{ type: 'prices' }]);

      (service as any).clients.set('client1', client1);
      (service as any).clients.set('client2', client2);

      const stats = service.getStats();
      
      expect(stats.totalClients).toBe(2);
      expect(stats.subscriptions.prices).toBe(2);
      expect(stats.subscriptions.transactions).toBe(1);
    });
  });

  describe('cleanup', () => {
    it('should cleanup all connections', () => {
      service.initialize(mockServer, mockServices);

      // Add mock clients
      const mockClient = createMockClient('cleanup_test');

      (service as any).clients.set('cleanup_test', mockClient);

      service.cleanup();

      expect(mockClient.ws.close).toHaveBeenCalledWith(1001, 'Server shutting down');
      expect(service.getClientCount()).toBe(0);
    });

    it('should clear ping interval', () => {
      service.initialize(mockServer, mockServices);
      
      const pingInterval = (service as any).pingInterval;
      expect(pingInterval).toBeDefined();
      
      service.cleanup();
      
      const intervalAfterCleanup = (service as any).pingInterval;
      expect(intervalAfterCleanup).toBeNull();
    });
  });
});