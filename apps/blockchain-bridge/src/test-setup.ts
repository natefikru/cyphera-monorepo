/**
 * Jest test setup file
 */

// Global test setup
beforeAll(() => {
  // Set test environment variables
  process.env.NODE_ENV = 'test';
  process.env.LOG_LEVEL = 'error'; // Reduce log noise in tests
  process.env.BASE_MAINNET_RPC_URL = 'https://test-rpc.example.com';
  process.env.PRIVATE_KEY = '0x' + '1'.repeat(64);
  process.env.CHAIN_ID = '8453';
});

// Global test cleanup
afterAll(() => {
  // Cleanup any global resources
});

// Mock console methods to reduce noise in tests
const originalError = console.error;
const originalWarn = console.warn;
const originalLog = console.log;

beforeEach(() => {
  console.error = jest.fn();
  console.warn = jest.fn();
  console.log = jest.fn();
});

afterEach(() => {
  console.error = originalError;
  console.warn = originalWarn;
  console.log = originalLog;
});