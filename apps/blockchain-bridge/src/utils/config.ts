/**
 * Configuration validation and management
 */
import { BridgeConfig } from '../types';

export function validateConfig(): BridgeConfig {
  const config: BridgeConfig = {
    port: parseInt(process.env.PORT || '3003'),
    chainId: parseInt(process.env.CHAIN_ID || '8453'),
    rpcUrl: process.env.BASE_MAINNET_RPC_URL || '',
    privateKey: process.env.PRIVATE_KEY || '',
    corsOrigins: process.env.CORS_ORIGINS || '*',
    logLevel: process.env.LOG_LEVEL || 'info',
    cacheEnabled: process.env.REDIS_URL ? true : false,
    cacheTtl: parseInt(process.env.CACHE_TTL || '5000'),
    wsPort: process.env.WS_PORT ? parseInt(process.env.WS_PORT) : undefined,
    rateLimitRequests: parseInt(process.env.RATE_LIMIT_REQUESTS || '100'),
    rateLimitWindow: parseInt(process.env.RATE_LIMIT_WINDOW || '60000')
  };

  // Validation
  if (!config.rpcUrl) {
    throw new Error('BASE_MAINNET_RPC_URL is required');
  }

  if (!config.privateKey) {
    throw new Error('PRIVATE_KEY is required');
  }

  if (config.privateKey.length !== 64 && !config.privateKey.startsWith('0x')) {
    throw new Error('PRIVATE_KEY must be a valid 64-character hex string or start with 0x');
  }

  if (![1, 8453].includes(config.chainId)) {
    console.warn(`Warning: Chain ID ${config.chainId} may not be fully supported`);
  }

  return config;
}

export function getContractAddresses(chainId: number) {
  switch (chainId) {
    case 8453: // Base Mainnet
      return {
        swapRouter: '0x2626664c2603336E57B271c5C0b26F421741e481',
        quoter: '0x3d4e44Eb1374240CE5F1B871ab261CD16335B76a',
        factory: '0x33128a8fC17869897dcE68Ed026d694621f6FDfD',
        weth: '0x4200000000000000000000000000000000000006'
      };
    case 1: // Ethereum Mainnet
      return {
        swapRouter: '0xE592427A0AEce92De3Edee1F18E0157C05861564',
        quoter: '0xb27308f9F90D607463bb33eA1BeBb41C27CE5AB6',
        factory: '0x1F98431c8aD98523631AE4a59f267346ea31F984',
        weth: '0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2'
      };
    default:
      throw new Error(`Unsupported chain ID: ${chainId}`);
  }
}