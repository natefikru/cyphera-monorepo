'use client';

import React, { useState } from 'react';
import { usePrivySmartAccount } from '@/hooks/privy/use-privy-smart-account';
import { logger } from '@/lib/core/logger/logger-utils';

interface FaucetRequest {
  blockchain: string;
  usdc: boolean;
  amount: string;
}

const SUPPORTED_CHAINS = [
  { value: 'ETH-SEPOLIA', label: 'Ethereum Sepolia', chainId: 11155111 },
  { value: 'BASE-SEPOLIA', label: 'Base Sepolia', chainId: 84532 },
  { value: 'ARB-SEPOLIA', label: 'Arbitrum Sepolia', chainId: 421614 },
  { value: 'OP-SEPOLIA', label: 'Optimism Sepolia', chainId: 11155420 },
  { value: 'MATIC-AMOY', label: 'Polygon Amoy', chainId: 80002 },
  { value: 'AVAX-FUJI', label: 'Avalanche Fuji', chainId: 43113 },
];

export const PrivyFaucet: React.FC = () => {
  const { smartAccountAddress, currentChainId, smartAccountReady } = usePrivySmartAccount();
  
  const [selectedChain, setSelectedChain] = useState('BASE-SEPOLIA');
  const [requestUsdc, setRequestUsdc] = useState(true);
  const [requestNative, setRequestNative] = useState(true);
  const [isLoading, setIsLoading] = useState(false);
  const [status, setStatus] = useState<{ type: 'success' | 'error' | null; message: string }>({
    type: null,
    message: '',
  });
  const [recentRequests, setRecentRequests] = useState<Array<{
    time: string;
    chain: string;
    type: string;
    status: 'success' | 'error';
  }>>([]);

  // Find current chain name
  const currentChainName = SUPPORTED_CHAINS.find(c => c.chainId === currentChainId)?.label || 'Unknown';

  const requestTokens = async (usdc: boolean) => {
    if (!smartAccountAddress) {
      setStatus({ type: 'error', message: 'Smart account address not available' });
      return;
    }

    setIsLoading(true);
    setStatus({ type: null, message: '' });

    try {
      logger.log(`🚰 Requesting ${usdc ? 'USDC' : 'native tokens'} from faucet...`);
      
      const response = await fetch('/api/faucet', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          address: smartAccountAddress,
          blockchain: selectedChain,
          usdc: usdc,
        }),
      });

      const data = await response.json();

      if (response.ok && data.success) {
        const message = `✅ Successfully requested ${usdc ? 'USDC' : 'native tokens'} on ${selectedChain}`;
        setStatus({ type: 'success', message });
        logger.log(message);
        
        // Add to recent requests
        setRecentRequests(prev => [{
          time: new Date().toLocaleTimeString(),
          chain: selectedChain,
          type: usdc ? 'USDC' : 'Native',
          status: 'success' as const,
        }, ...prev].slice(0, 5));
      } else {
        const message = data.message || `Failed to request ${usdc ? 'USDC' : 'native tokens'}`;
        setStatus({ type: 'error', message });
        logger.error('❌ Faucet request failed:', data);
        
        // Add to recent requests
        setRecentRequests(prev => [{
          time: new Date().toLocaleTimeString(),
          chain: selectedChain,
          type: usdc ? 'USDC' : 'Native',
          status: 'error' as const,
        }, ...prev].slice(0, 5));
      }
    } catch (error: any) {
      const message = `Network error: ${error.message}`;
      setStatus({ type: 'error', message });
      logger.error('❌ Faucet request error:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleRequestAll = async () => {
    if (requestUsdc) {
      await requestTokens(true);
      // Small delay between requests
      await new Promise(resolve => setTimeout(resolve, 1000));
    }
    if (requestNative) {
      await requestTokens(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Faucet Card */}
      <div className="bg-white rounded-lg shadow-md p-6">
        <h2 className="text-xl font-bold mb-4">🚰 Test Token Faucet</h2>
        
        {/* Current Account Info */}
        <div className="mb-4 p-3 bg-gray-50 rounded">
          <div className="text-sm space-y-1">
            <div className="flex justify-between">
              <span className="font-medium">Smart Account:</span>
              <span className="font-mono text-xs">
                {smartAccountAddress ? 
                  `${smartAccountAddress.slice(0, 6)}...${smartAccountAddress.slice(-4)}` : 
                  'Not available'}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="font-medium">Current Network:</span>
              <span className="text-xs">{currentChainName}</span>
            </div>
          </div>
        </div>

        {/* Chain Selection */}
        <div className="mb-4">
          <label className="block text-sm font-medium mb-2">
            Select Network
          </label>
          <select
            value={selectedChain}
            onChange={(e) => setSelectedChain(e.target.value)}
            disabled={isLoading}
            className="w-full px-3 py-2 border rounded-lg disabled:opacity-50"
          >
            {SUPPORTED_CHAINS.map(chain => (
              <option key={chain.value} value={chain.value}>
                {chain.label} {chain.chainId === currentChainId && '(Current)'}
              </option>
            ))}
          </select>
        </div>

        {/* Token Type Selection */}
        <div className="mb-4">
          <label className="block text-sm font-medium mb-2">
            Token Types to Request
          </label>
          <div className="space-y-2">
            <label className="flex items-center">
              <input
                type="checkbox"
                checked={requestUsdc}
                onChange={(e) => setRequestUsdc(e.target.checked)}
                disabled={isLoading}
                className="mr-2"
              />
              <span className="text-sm">USDC (Test stablecoin)</span>
            </label>
            <label className="flex items-center">
              <input
                type="checkbox"
                checked={requestNative}
                onChange={(e) => setRequestNative(e.target.checked)}
                disabled={isLoading}
                className="mr-2"
              />
              <span className="text-sm">Native Token (ETH, MATIC, etc.)</span>
            </label>
          </div>
        </div>

        {/* Request Buttons */}
        <div className="flex gap-3">
          <button
            onClick={handleRequestAll}
            disabled={!smartAccountReady || isLoading || (!requestUsdc && !requestNative)}
            className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isLoading ? 'Requesting...' : 'Request Tokens'}
          </button>
        </div>

        {/* Status Message */}
        {status.type && (
          <div className={`mt-4 p-3 rounded-lg ${
            status.type === 'success' ? 'bg-green-50 text-green-800' : 'bg-red-50 text-red-800'
          }`}>
            <p className="text-sm">{status.message}</p>
          </div>
        )}

        {/* Info Box */}
        <div className="mt-4 p-3 bg-blue-50 rounded-lg">
          <p className="text-sm text-blue-800">
            <strong>ℹ️ Note:</strong> Circle's testnet faucet provides test tokens for development. 
            There may be rate limits. USDC typically provides 10 test USDC per request.
          </p>
        </div>
      </div>

      {/* Recent Requests */}
      {recentRequests.length > 0 && (
        <div className="bg-white rounded-lg shadow-md p-6">
          <h3 className="text-lg font-bold mb-3">Recent Faucet Requests</h3>
          <div className="space-y-2">
            {recentRequests.map((req, index) => (
              <div key={index} className="flex items-center justify-between text-sm p-2 bg-gray-50 rounded">
                <span className="text-gray-600">{req.time}</span>
                <span className="font-medium">{req.chain}</span>
                <span className="px-2 py-1 rounded text-xs bg-gray-200">{req.type}</span>
                <span className={`px-2 py-1 rounded text-xs ${
                  req.status === 'success' ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                }`}>
                  {req.status === 'success' ? '✓' : '✗'}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Quick Actions */}
      <div className="bg-gray-50 rounded-lg p-4">
        <h4 className="font-medium mb-2">Quick Actions</h4>
        <div className="grid grid-cols-2 gap-2">
          <button
            onClick={() => requestTokens(true)}
            disabled={!smartAccountReady || isLoading}
            className="px-3 py-2 bg-green-600 text-white text-sm rounded hover:bg-green-700 disabled:opacity-50"
          >
            Get USDC Only
          </button>
          <button
            onClick={() => requestTokens(false)}
            disabled={!smartAccountReady || isLoading}
            className="px-3 py-2 bg-purple-600 text-white text-sm rounded hover:bg-purple-700 disabled:opacity-50"
          >
            Get Native Only
          </button>
        </div>
      </div>
    </div>
  );
};