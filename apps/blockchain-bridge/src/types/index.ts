/**
 * Type definitions for the Cyphera Blockchain Bridge
 */

export interface TokenInfo {
  symbol: string;
  name: string;
  address: string;
  decimals: number;
  chainId?: number;
}

export interface QuoteRequest {
  tokenIn: string;
  tokenOut: string;
  amountIn: string | number;
  slippage?: number;
}

export interface QuoteResponse {
  success: boolean;
  quote: {
    tokenIn: string;
    tokenOut: string;
    amountIn: string;
    estimatedOut: string;
    minAmountOut: string;
    bestFee: string;
    slippage: string;
    priceImpact: string;
  };
  error?: string;
}

export interface SwapRequest {
  tokenIn: string;
  tokenOut: string;
  amountIn: string | number;
  minAmountOut: string | number;
  slippage?: number;
  recipient?: string;
}

export interface SwapResponse {
  success: boolean;
  transaction?: {
    hash: string;
    blockNumber: number;
    gasUsed: string;
    status: 'success' | 'failed';
  };
  swap?: {
    tokenIn: string;
    tokenOut: string;
    amountIn: string;
    minAmountOut: string;
    actualGasUsed: string;
    poolUsed: string;
    feeUsed: string;
  };
  error?: string;
}

export interface HealthResponse {
  status: 'healthy' | 'degraded' | 'unhealthy';
  service: string;
  wallet: string;
  chainId: number;
  timestamp: number;
  checks: {
    rpc: boolean;
    wallet: boolean;
    contracts: boolean;
    cache?: boolean;
  };
}

export interface PriceStreamData {
  symbol: string;
  price: number;
  timestamp: number;
  volume24h?: number;
  change24h?: number;
}

export interface TransactionStatus {
  hash: string;
  status: 'pending' | 'confirmed' | 'failed';
  blockNumber?: number;
  gasUsed?: string;
  gasPrice?: string;
  value?: string;
  logs?: any[];
}

export interface BalanceInfo {
  symbol: string;
  balance: string;
  decimals: number;
  address: string;
  usdValue?: number;
}

export interface NetworkInfo {
  chainId: number;
  name: string;
  rpcUrl: string;
  blockNumber: number;
  gasPrice: string;
}

export interface BridgeConfig {
  port: number;
  chainId: number;
  rpcUrl: string;
  privateKey: string;
  corsOrigins: string;
  logLevel: string;
  cacheEnabled: boolean;
  cacheTtl: number;
  wsPort?: number;
  rateLimitRequests: number;
  rateLimitWindow: number;
}

export interface PoolInfo {
  address: string;
  token0: TokenInfo;
  token1: TokenInfo;
  fee: number;
  liquidity: string;
  sqrtPriceX96: string;
}

export interface TradeRoute {
  path: string[];
  pools: PoolInfo[];
  expectedOutput: string;
  priceImpact: number;
  gasCost: string;
}

// WebSocket message types
export interface WSMessage {
  type: 'subscribe' | 'unsubscribe' | 'price' | 'transaction' | 'error';
  data: any;
}

export interface WSSubscription {
  type: 'prices' | 'transactions' | 'blocks';
  symbols?: string[];
  addresses?: string[];
}

// Error types
export interface BridgeError {
  code: string;
  message: string;
  details?: any;
  timestamp: number;
}

export const ERROR_CODES = {
  INVALID_TOKEN: 'INVALID_TOKEN',
  INSUFFICIENT_LIQUIDITY: 'INSUFFICIENT_LIQUIDITY',
  SLIPPAGE_EXCEEDED: 'SLIPPAGE_EXCEEDED',
  TRANSACTION_FAILED: 'TRANSACTION_FAILED',
  NETWORK_ERROR: 'NETWORK_ERROR',
  INVALID_PARAMS: 'INVALID_PARAMS',
  RATE_LIMITED: 'RATE_LIMITED',
  SERVICE_UNAVAILABLE: 'SERVICE_UNAVAILABLE',
} as const;

export type ErrorCode = typeof ERROR_CODES[keyof typeof ERROR_CODES];