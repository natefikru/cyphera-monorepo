'use client';

import React, { useState, useEffect } from 'react';
import { usePrivy } from '@privy-io/react-auth';
import { usePrivySmartAccount } from '@/hooks/privy/use-privy-smart-account';
import { MoonPayProvider, MoonPaySellWidget } from '@moonpay/moonpay-react';
import { parseEther, formatEther } from 'viem';
import { createPublicClient, http } from 'viem';
import { baseSepolia, sepolia } from 'viem/chains';
import { logger } from '@/lib/core/logger/logger-utils';

const MOONPAY_API_KEY = process.env.NEXT_PUBLIC_MOONPAY_API_KEY || '';
const MOONPAY_ENVIRONMENT = process.env.NEXT_PUBLIC_MOONPAY_ENVIRONMENT || 'sandbox';

// Mock USD conversion rate (in production, fetch from price API)
const ETH_TO_USD = 2500; // $2500 per ETH
const USDC_TO_USD = 1; // $1 per USDC

export const PrivyAutonomousOfframp: React.FC = () => {
  const { authenticated } = usePrivy();
  const {
    smartAccount,
    smartAccountAddress,
    smartAccountReady,
    isDeployed,
    bundlerClient,
    pimlicoClient,
    currentChainId,
  } = usePrivySmartAccount();

  // Balance states
  const [ethBalance, setEthBalance] = useState<string>('0');
  const [usdcBalance, setUsdcBalance] = useState<string>('0');
  const [totalUsdValue, setTotalUsdValue] = useState<number>(0);
  const [isLoadingBalance, setIsLoadingBalance] = useState(false);

  // Autonomous settings
  const [autonomousEnabled, setAutonomousEnabled] = useState(false);
  const [threshold, setThreshold] = useState(100); // USD
  const [schedule, setSchedule] = useState<'threshold' | 'daily' | 'weekly' | 'monthly'>('threshold');
  const [scheduledTime, setScheduledTime] = useState('09:00');
  const [lastOffRamp, setLastOffRamp] = useState<Date | null>(null);
  
  // Off-ramp states
  const [showWidget, setShowWidget] = useState(false);
  const [offRampAmount, setOffRampAmount] = useState('50');
  const [offRampCurrency, setOffRampCurrency] = useState('eth');
  const [activityLog, setActivityLog] = useState<string[]>([]);
  const [hasCompletedKYC, setHasCompletedKYC] = useState(false);
  const [savedBankAccount, setSavedBankAccount] = useState<string | null>(null);

  // Create public client for balance queries
  const getPublicClient = () => {
    const chain = currentChainId === 84532 ? baseSepolia : sepolia;
    return createPublicClient({
      chain,
      transport: http(),
    });
  };

  // Add to activity log
  const addActivity = (message: string) => {
    const timestamp = new Date().toLocaleTimeString();
    setActivityLog(prev => [`[${timestamp}] ${message}`, ...prev].slice(0, 20));
  };

  // Fetch wallet balance
  const fetchBalance = async () => {
    if (!smartAccountAddress) return;

    setIsLoadingBalance(true);
    try {
      const publicClient = getPublicClient();
      
      // Get ETH balance
      const ethBalanceWei = await publicClient.getBalance({ 
        address: smartAccountAddress as `0x${string}` 
      });
      const ethBalanceFormatted = formatEther(ethBalanceWei);
      setEthBalance(ethBalanceFormatted);

      // TODO: Get USDC balance (requires ERC20 ABI)
      // For now, mock it
      setUsdcBalance('0');

      // Calculate total USD value
      const ethUsd = parseFloat(ethBalanceFormatted) * ETH_TO_USD;
      const usdcUsd = parseFloat('0') * USDC_TO_USD;
      const total = ethUsd + usdcUsd;
      setTotalUsdValue(total);

      addActivity(`Balance updated: $${total.toFixed(2)}`);
    } catch (error: any) {
      logger.error('Failed to fetch balance:', error);
      addActivity(`Error fetching balance: ${error.message}`);
    } finally {
      setIsLoadingBalance(false);
    }
  };

  // Check if should trigger autonomous off-ramp
  const checkAutonomousTrigger = () => {
    if (!autonomousEnabled) return false;

    if (schedule === 'threshold') {
      return totalUsdValue >= threshold;
    }

    // For scheduled off-ramps, check if it's time
    const now = new Date();
    const [hours, minutes] = scheduledTime.split(':').map(Number);
    const scheduledToday = new Date();
    scheduledToday.setHours(hours, minutes, 0, 0);

    if (lastOffRamp) {
      const timeSinceLastOffRamp = now.getTime() - lastOffRamp.getTime();
      const oneDay = 24 * 60 * 60 * 1000;
      const oneWeek = 7 * oneDay;
      const oneMonth = 30 * oneDay;

      switch (schedule) {
        case 'daily':
          return timeSinceLastOffRamp >= oneDay && now >= scheduledToday;
        case 'weekly':
          return timeSinceLastOffRamp >= oneWeek && now >= scheduledToday;
        case 'monthly':
          return timeSinceLastOffRamp >= oneMonth && now >= scheduledToday;
      }
    }

    return false;
  };

  // Initiate autonomous off-ramp
  const initiateAutonomousOffRamp = async () => {
    if (!hasCompletedKYC) {
      addActivity('⚠️ KYC required for autonomous off-ramp');
      return;
    }

    if (!savedBankAccount) {
      addActivity('⚠️ Bank account required for autonomous off-ramp');
      return;
    }

    // Calculate off-ramp amount (leave $10 buffer)
    const amountToOffRamp = Math.max(totalUsdValue - 10, 30); // Min $30 for MoonPay
    
    if (amountToOffRamp < 30) {
      addActivity(`Balance too low for off-ramp (min $30, have $${totalUsdValue.toFixed(2)})`);
      return;
    }

    addActivity(`🚀 Initiating autonomous off-ramp of $${amountToOffRamp.toFixed(2)}`);
    
    // Set amount and open widget
    setOffRampAmount(amountToOffRamp.toString());
    setShowWidget(true);
    setLastOffRamp(new Date());
  };

  // Handle deposit initiation for autonomous mode
  const handleAutonomousDeposit = async (properties: any) => {
    const { cryptoCurrency, cryptoCurrencyAmount, depositWalletAddress } = properties;
    
    addActivity(`📤 Auto-sending ${cryptoCurrencyAmount} ${cryptoCurrency?.code} to MoonPay`);
    
    try {
      if (!bundlerClient || !smartAccount || !pimlicoClient) {
        throw new Error('Smart account not ready');
      }

      // Fetch gas prices
      const gasInfo = await pimlicoClient.getUserOperationGasPrice();
      const gasPrices = {
        maxFeePerGas: BigInt(gasInfo.fast.maxFeePerGas),
        maxPriorityFeePerGas: BigInt(gasInfo.fast.maxPriorityFeePerGas),
      };
      
      // Send transaction
      const userOpHash = await bundlerClient.sendUserOperation({
        account: smartAccount,
        calls: [{
          to: depositWalletAddress as `0x${string}`,
          value: parseEther(cryptoCurrencyAmount),
          data: '0x' as `0x${string}`,
        }],
        maxFeePerGas: gasPrices.maxFeePerGas,
        maxPriorityFeePerGas: gasPrices.maxPriorityFeePerGas,
      });

      const receipt = await bundlerClient.waitForUserOperationReceipt({
        hash: userOpHash,
        timeout: 60000,
      });

      if (!receipt.success) {
        throw new Error('Transaction failed');
      }

      addActivity(`✅ Autonomous off-ramp completed! TX: ${receipt.receipt.transactionHash.slice(0, 10)}...`);
      return { depositId: receipt.receipt.transactionHash };
    } catch (error: any) {
      addActivity(`❌ Auto-send failed: ${error.message}`);
      return { depositId: 'failed' };
    }
  };

  // Monitor balance and triggers
  useEffect(() => {
    if (!smartAccountReady || !isDeployed) return;

    // Initial balance fetch
    fetchBalance();

    // Set up interval for balance monitoring
    const interval = setInterval(() => {
      fetchBalance();
      
      // Check if should trigger autonomous off-ramp
      if (checkAutonomousTrigger()) {
        initiateAutonomousOffRamp();
      }
    }, 60000); // Check every minute

    return () => clearInterval(interval);
  }, [smartAccountReady, isDeployed, autonomousEnabled, threshold, schedule]);

  if (!authenticated) {
    return (
      <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
        <p className="text-yellow-800">Please authenticate first to use autonomous off-ramp.</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Balance Overview */}
      <div className="bg-white rounded-lg shadow-md p-6">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-xl font-bold">Wallet Balance</h2>
          <button
            onClick={fetchBalance}
            disabled={isLoadingBalance}
            className="px-3 py-1 bg-blue-600 text-white rounded text-sm hover:bg-blue-700 disabled:opacity-50"
          >
            {isLoadingBalance ? 'Loading...' : 'Refresh'}
          </button>
        </div>
        
        <div className="grid grid-cols-3 gap-4">
          <div>
            <p className="text-sm text-gray-600">ETH Balance</p>
            <p className="text-lg font-mono">{parseFloat(ethBalance).toFixed(4)} ETH</p>
            <p className="text-xs text-gray-500">${(parseFloat(ethBalance) * ETH_TO_USD).toFixed(2)}</p>
          </div>
          <div>
            <p className="text-sm text-gray-600">USDC Balance</p>
            <p className="text-lg font-mono">{parseFloat(usdcBalance).toFixed(2)} USDC</p>
            <p className="text-xs text-gray-500">${(parseFloat(usdcBalance) * USDC_TO_USD).toFixed(2)}</p>
          </div>
          <div>
            <p className="text-sm text-gray-600">Total USD Value</p>
            <p className="text-lg font-bold text-green-600">${totalUsdValue.toFixed(2)}</p>
            {totalUsdValue >= threshold && autonomousEnabled && (
              <p className="text-xs text-green-500">✓ Above threshold</p>
            )}
          </div>
        </div>
      </div>

      {/* Autonomous Settings */}
      <div className="bg-white rounded-lg shadow-md p-6">
        <h2 className="text-xl font-bold mb-4">Autonomous Off-Ramp Settings</h2>
        
        <div className="space-y-4">
          {/* Enable/Disable Toggle */}
          <div className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
            <div>
              <p className="font-medium">Enable Autonomous Off-Ramp</p>
              <p className="text-sm text-gray-600">Automatically off-ramp based on your settings</p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                checked={autonomousEnabled}
                onChange={(e) => {
                  setAutonomousEnabled(e.target.checked);
                  addActivity(e.target.checked ? '🟢 Autonomous off-ramp enabled' : '🔴 Autonomous off-ramp disabled');
                }}
                className="sr-only peer"
              />
              <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
            </label>
          </div>

          {/* Schedule Type */}
          <div>
            <label className="block text-sm font-medium mb-2">Off-Ramp Trigger</label>
            <select
              value={schedule}
              onChange={(e) => setSchedule(e.target.value as any)}
              disabled={!autonomousEnabled}
              className="w-full px-3 py-2 border rounded-lg disabled:opacity-50"
            >
              <option value="threshold">Balance Threshold</option>
              <option value="daily">Daily</option>
              <option value="weekly">Weekly</option>
              <option value="monthly">Monthly</option>
            </select>
          </div>

          {/* Threshold Setting */}
          {schedule === 'threshold' && (
            <div>
              <label className="block text-sm font-medium mb-2">
                Threshold Amount (USD)
              </label>
              <input
                type="number"
                min="30"
                value={threshold}
                onChange={(e) => setThreshold(Number(e.target.value))}
                disabled={!autonomousEnabled}
                className="w-full px-3 py-2 border rounded-lg disabled:opacity-50"
              />
              <p className="text-xs text-gray-500 mt-1">
                Off-ramp when balance exceeds ${threshold}
              </p>
            </div>
          )}

          {/* Scheduled Time */}
          {schedule !== 'threshold' && (
            <div>
              <label className="block text-sm font-medium mb-2">
                Scheduled Time
              </label>
              <input
                type="time"
                value={scheduledTime}
                onChange={(e) => setScheduledTime(e.target.value)}
                disabled={!autonomousEnabled}
                className="w-full px-3 py-2 border rounded-lg disabled:opacity-50"
              />
            </div>
          )}

          {/* KYC Status */}
          <div className="p-3 bg-blue-50 rounded-lg">
            <div className="flex items-center justify-between">
              <div>
                <p className="font-medium text-blue-900">KYC Status</p>
                <p className="text-sm text-blue-700">
                  {hasCompletedKYC ? 'Completed ✓' : 'Required for autonomous off-ramp'}
                </p>
              </div>
              {!hasCompletedKYC && (
                <button
                  onClick={() => {
                    setShowWidget(true);
                    addActivity('Opening MoonPay for KYC');
                  }}
                  className="px-3 py-1 bg-blue-600 text-white rounded text-sm"
                >
                  Complete KYC
                </button>
              )}
            </div>
          </div>

          {/* Last Off-Ramp */}
          {lastOffRamp && (
            <div className="p-3 bg-gray-50 rounded">
              <p className="text-sm text-gray-600">
                Last off-ramp: {lastOffRamp.toLocaleString()}
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Manual Trigger */}
      <div className="bg-white rounded-lg shadow-md p-6">
        <h3 className="text-lg font-bold mb-4">Manual Off-Ramp</h3>
        <div className="flex gap-4">
          <input
            type="number"
            min="30"
            value={offRampAmount}
            onChange={(e) => setOffRampAmount(e.target.value)}
            className="flex-1 px-3 py-2 border rounded-lg"
            placeholder="Amount in USD"
          />
          <button
            onClick={() => {
              setShowWidget(true);
              addActivity(`Manual off-ramp initiated: $${offRampAmount}`);
            }}
            disabled={!smartAccountReady || parseFloat(offRampAmount) < 30}
            className="px-6 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50"
          >
            Off-Ramp Now
          </button>
        </div>
      </div>

      {/* Activity Log */}
      <div className="bg-white rounded-lg shadow-md p-6">
        <h3 className="text-lg font-bold mb-4">Activity Log</h3>
        <div className="bg-gray-50 rounded p-4 h-48 overflow-y-auto">
          {activityLog.length > 0 ? (
            activityLog.map((log, index) => (
              <div key={index} className="text-sm text-gray-600 mb-1">
                {log}
              </div>
            ))
          ) : (
            <p className="text-sm text-gray-400">No activity yet</p>
          )}
        </div>
      </div>

      {/* MoonPay Widget */}
      {showWidget && smartAccountAddress && (
        <MoonPayProvider apiKey={MOONPAY_API_KEY}>
          <MoonPaySellWidget
            variant="overlay"
            environment={MOONPAY_ENVIRONMENT as 'sandbox' | 'production'}
            defaultBaseCurrencyCode={offRampCurrency}
            quoteCurrencyCode="usd"
            refundWalletAddress={smartAccountAddress}
            quoteCurrencyAmount={offRampAmount}
            onLogin={async () => {
              addActivity('User logged in to MoonPay');
              setHasCompletedKYC(true); // Mock - in production, check actual status
            }}
            onKycCompleted={() => {
              addActivity('KYC completed');
              setHasCompletedKYC(true);
            }}
            onInitiateDeposit={async (properties) => {
              const result = await handleAutonomousDeposit(properties);
              return { ...result, cancelTransactionOnError: false };
            }}
            onTransactionStatusChanged={(status: any) => {
              addActivity(`MoonPay status: ${status?.status}`);
            }}
            visible={showWidget}
            onCloseOverlay={() => setShowWidget(false)}
          />
        </MoonPayProvider>
      )}
    </div>
  );
};