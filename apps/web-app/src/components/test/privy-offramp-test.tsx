'use client';

import React, { useState } from 'react';
import { usePrivy } from '@privy-io/react-auth';
import { usePrivySmartAccount } from '@/hooks/privy/use-privy-smart-account';
import { MoonPayProvider, MoonPaySellWidget } from '@moonpay/moonpay-react';
import { parseEther, formatEther, encodeFunctionData, parseUnits } from 'viem';
import { logger } from '@/lib/core/logger/logger-utils';

// USDC contract addresses on different networks
const USDC_ADDRESSES: Record<number, string> = {
  11155111: '0x1c7D4B196Cb0C7B01d743Fbc6116a902379C7238', // Ethereum Sepolia
  84532: '0x036CbD53842c5426634e7929541eC2318f3dCF7e', // Base Sepolia
};

// ERC20 ABI for transfer function
const ERC20_ABI = [
  {
    inputs: [
      { name: 'to', type: 'address' },
      { name: 'amount', type: 'uint256' }
    ],
    name: 'transfer',
    outputs: [{ name: '', type: 'bool' }],
    stateMutability: 'nonpayable',
    type: 'function',
  },
] as const;

const MOONPAY_API_KEY = process.env.NEXT_PUBLIC_MOONPAY_API_KEY || '';
const MOONPAY_ENVIRONMENT = process.env.NEXT_PUBLIC_MOONPAY_ENVIRONMENT || 'sandbox';
const MOONPAY_URL = MOONPAY_ENVIRONMENT === 'sandbox' 
  ? 'https://sell-sandbox.moonpay.com' 
  : 'https://sell.moonpay.com';

// MoonPay network codes for testnets
const MOONPAY_NETWORKS: Record<number, string> = {
  11155111: 'ethereum_sepolia', // Ethereum Sepolia
  84532: 'base_sepolia', // Base Sepolia
  1: 'ethereum', // Ethereum Mainnet (fallback)
  8453: 'base', // Base Mainnet (fallback)
};

export const PrivyOfframpTest: React.FC = () => {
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

  // URL Method States
  const [urlAmount, setUrlAmount] = useState('50');
  const [urlCurrency, setUrlCurrency] = useState('eth');
  const [destinationAddress, setDestinationAddress] = useState('');
  const [isSendingTx, setIsSendingTx] = useState(false);
  
  // SDK Method States
  const [sdkAmount, setSdkAmount] = useState('50');
  const [sdkCurrency, setSdkCurrency] = useState('eth');
  const [showWidget, setShowWidget] = useState(false);
  const [eventLog, setEventLog] = useState<string[]>([]);
  const [depositMode, setDepositMode] = useState<'auto' | 'semi' | 'manual'>('auto');
  const [pendingDeposit, setPendingDeposit] = useState<any>(null);
  const [showDepositConfirm, setShowDepositConfirm] = useState(false);
  
  // Shared States
  const [txHash, setTxHash] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isTransactionInProgress, setIsTransactionInProgress] = useState(false);
  
  // Transaction Status Tracking
  const [transactionStatus, setTransactionStatus] = useState<{
    moonpayOrderId?: string;
    cryptoAmount?: string;
    cryptoCurrency?: string;
    destinationAddress?: string;
    blockchainTxHash?: string;
    status?: 'pending' | 'waitingForDeposit' | 'processing' | 'completed' | 'failed';
    timestamp?: string;
  }>({});

  // Helper function to get explorer URL
  const getExplorerUrl = (chainId: number, hash: string): string => {
    switch (chainId) {
      case 84532: // Base Sepolia
        return `https://sepolia.basescan.org/tx/${hash}`;
      case 11155111: // Ethereum Sepolia
        return `https://sepolia.etherscan.io/tx/${hash}`;
      default:
        return `https://etherscan.io/tx/${hash}`;
    }
  };

  // URL Method: Open MoonPay in new tab
  const handleOpenMoonPayURL = () => {
    if (!smartAccountAddress) {
      setError('Smart account address not available');
      return;
    }

    // For sandbox, MoonPay may not support testnet currency codes
    // Use standard currency codes and let MoonPay handle the network
    const params = new URLSearchParams({
      apiKey: MOONPAY_API_KEY,
      refundWalletAddress: smartAccountAddress,
      baseCurrencyCode: urlCurrency, // Just 'eth' or 'usdc'
      quoteCurrencyCode: 'usd',
      quoteCurrencyAmount: urlAmount,
    });

    const moonpayUrl = `${MOONPAY_URL}?${params.toString()}`;
    logger.log('🌙 Opening MoonPay URL:', { currency: urlCurrency, amount: urlAmount });
    logger.log('🌙 Full URL:', moonpayUrl);
    window.open(moonpayUrl, '_blank');
  };

  // URL Method: Send transaction to MoonPay destination
  const handleSendToMoonPay = async () => {
    if (!destinationAddress) {
      setError('Please enter the destination address from MoonPay');
      return;
    }

    if (!bundlerClient || !smartAccount || !pimlicoClient) {
      setError('Smart account or clients not ready');
      return;
    }

    setIsSendingTx(true);
    setError(null);
    setTxHash(null);

    try {
      logger.log('📤 Sending crypto to MoonPay destination:', destinationAddress);
      
      // Fetch gas prices
      logger.log('⛽ Fetching gas prices from Pimlico...');
      const gasInfo = await pimlicoClient.getUserOperationGasPrice();
      
      // Add 10% buffer to gas prices to ensure they're sufficient
      let maxFeePerGas = BigInt(gasInfo.fast.maxFeePerGas);
      let maxPriorityFeePerGas = BigInt(gasInfo.fast.maxPriorityFeePerGas);
      
      // Apply 10% buffer
      maxFeePerGas = (maxFeePerGas * BigInt(110)) / BigInt(100);
      maxPriorityFeePerGas = (maxPriorityFeePerGas * BigInt(110)) / BigInt(100);
      
      // Ensure minimum gas price for Ethereum Sepolia
      if (currentChainId === 11155111) { // Ethereum Sepolia
        const minGasPrice = BigInt(200000000); // 0.2 gwei minimum
        if (maxFeePerGas < minGasPrice) {
          maxFeePerGas = minGasPrice;
        }
        if (maxPriorityFeePerGas < BigInt(100000000)) { // 0.1 gwei minimum priority
          maxPriorityFeePerGas = BigInt(100000000);
        }
      }
      
      logger.log(`⛽ Gas prices with buffer: maxFeePerGas: ${maxFeePerGas.toString()} wei, maxPriorityFeePerGas: ${maxPriorityFeePerGas.toString()} wei`);
      logger.log('📊 Sending UserOperation to MoonPay...');
      
      // Prepare the transaction call based on currency
      let call;
      if (urlCurrency.toLowerCase() === 'usdc') {
        // USDC transfer
        const usdcAddress = USDC_ADDRESSES[currentChainId];
        if (!usdcAddress) {
          throw new Error('USDC not supported on this network');
        }
        
        // Encode ERC20 transfer function
        const transferData = encodeFunctionData({
          abi: ERC20_ABI,
          functionName: 'transfer',
          args: [destinationAddress as `0x${string}`, parseUnits(urlAmount, 6)], // USDC has 6 decimals
        });
        
        call = {
          to: usdcAddress as `0x${string}`,
          value: BigInt(0),
          data: transferData,
        };
        
        logger.log('📊 Sending USDC transfer to:', destinationAddress);
      } else {
        // ETH transfer
        call = {
          to: destinationAddress as `0x${string}`,
          value: parseEther(urlAmount),
          data: '0x' as `0x${string}`,
        };
        
        logger.log('📊 Sending ETH transfer to:', destinationAddress);
      }
      
      const userOpHash = await bundlerClient.sendUserOperation({
        account: smartAccount,
        calls: [call],
        maxFeePerGas,
        maxPriorityFeePerGas,
      });

      logger.log('📊 UserOperation sent:', userOpHash);
      logger.log('⏳ Waiting for confirmation...');
      
      const receipt = await bundlerClient.waitForUserOperationReceipt({
        hash: userOpHash,
        timeout: 60000,
      });

      if (!receipt.success) {
        throw new Error('UserOperation did not succeed');
      }

      const hash = receipt.receipt.transactionHash;
      setTxHash(hash);
      logger.log('✅ Transaction successful! Hash:', hash);
    } catch (err: any) {
      logger.error('❌ Transaction failed:', err);
      
      // Provide more user-friendly error messages
      let errorMessage = 'Failed to send transaction';
      if (err.message?.includes('insufficient funds')) {
        errorMessage = 'Insufficient funds in your wallet. Please add more funds.';
      } else if (err.message?.includes('gas')) {
        errorMessage = 'Gas estimation failed. The network may be congested. Please try again.';
      } else if (err.message?.includes('rejected')) {
        errorMessage = 'Transaction was rejected. Please try again.';
      } else if (err.message) {
        errorMessage = err.message;
      }
      
      setError(errorMessage);
    } finally {
      setIsSendingTx(false);
    }
  };

  // SDK Method: Add event to log
  const addEventLog = (event: string) => {
    const timestamp = new Date().toLocaleTimeString();
    setEventLog(prev => [`[${timestamp}] ${event}`, ...prev].slice(0, 10));
  };

  // SDK Method: Handle widget status changes
  const handleTransactionStatusChanged = (status: any) => {
    logger.log('🔄 MoonPay status changed:', status);
    addEventLog(`Status: ${status?.status || 'unknown'}`);
    
    // Update transaction status tracking
    setTransactionStatus(prev => ({
      ...prev,
      moonpayOrderId: status?.id || prev.moonpayOrderId,
      status: status?.status || prev.status,
      cryptoAmount: status?.cryptoAmount || prev.cryptoAmount,
      cryptoCurrency: status?.cryptoCurrency || prev.cryptoCurrency,
      destinationAddress: status?.depositAddress || prev.destinationAddress,
      timestamp: new Date().toISOString(),
    }));
    
    // Check different status states
    if (status?.status === 'waitingForCrypto' && status?.depositAddress) {
      addEventLog(`📍 Deposit address: ${status.depositAddress?.slice(0, 10)}...`);
      addEventLog(`💰 Waiting for ${status?.cryptoAmount} ${status?.cryptoCurrency}`);
    } else if (status?.status === 'processing') {
      addEventLog(`⚙️ MoonPay is processing your transaction`);
    } else if (status?.status === 'completed') {
      addEventLog(`✅ Off-ramp completed successfully!`);
    } else if (status?.status === 'failed') {
      addEventLog(`❌ Transaction failed: ${status?.failureReason || 'Unknown reason'}`);
    }
  };

  // Handle MoonPay deposit initiation
  const handleInitiateDeposit = async (properties: any) => {
    const { cryptoCurrency, cryptoCurrencyAmount, depositWalletAddress } = properties;
    
    logger.log('💰 MoonPay requesting deposit:', {
      currency: cryptoCurrency?.code,
      amount: cryptoCurrencyAmount,
      address: depositWalletAddress,
      mode: depositMode
    });
    
    addEventLog(`Deposit requested: ${cryptoCurrencyAmount} ${cryptoCurrency?.code} to ${depositWalletAddress?.slice(0, 10)}...`);
    
    // Store deposit details for potential use
    setPendingDeposit({
      currency: cryptoCurrency?.code || 'ETH',
      amount: cryptoCurrencyAmount,
      address: depositWalletAddress
    });

    if (depositMode === 'auto') {
      // Auto mode: Send immediately
      try {
        setIsTransactionInProgress(true);
        addEventLog('🚀 Auto-sending via smart account...');
        const txHash = await sendCryptoToMoonPayAuto(
          depositWalletAddress,
          cryptoCurrencyAmount,
          cryptoCurrency?.code || 'ETH'
        );
        addEventLog(`✅ Auto-sent! TX: ${txHash?.slice(0, 10)}...`);
        setTxHash(txHash); // Store the transaction hash for display
        
        // Update transaction status with blockchain hash
        setTransactionStatus(prev => ({
          ...prev,
          blockchainTxHash: txHash,
          status: 'processing',
        }));
        
        // Close the widget after successful transaction
        // MoonPay should have received the transaction and doesn't need to stay open
        setTimeout(() => {
          setShowWidget(false);
          setIsTransactionInProgress(false);
          addEventLog('✅ Off-ramp transaction sent - widget closed');
        }, 3000); // Give 3 seconds for MoonPay to show success state
        
        return { depositId: txHash };
      } catch (error: any) {
        addEventLog(`❌ Auto-send failed: ${error.message}`);
        setError(error.message);
        setIsTransactionInProgress(false);
        return { depositId: 'failed' };
      }
    } else if (depositMode === 'semi') {
      // Semi-auto mode: Show confirmation
      // Don't close the widget, just show confirmation on top
      setShowDepositConfirm(true);
      addEventLog('⏸️ Waiting for user confirmation...');
      // Return a promise that will be resolved when user confirms
      return new Promise((resolve) => {
        // Store the resolve function to be called later
        (window as any).__moonpayDepositResolve = resolve;
      });
    } else {
      // Manual mode: Just display info
      addEventLog('📋 Manual mode - send from any wallet');
      return { depositId: 'manual_mode' };
    }
  };

  // Helper function for retry with exponential backoff
  const retryWithBackoff = async <T,>(
    fn: () => Promise<T>,
    maxRetries: number = 3,
    initialDelay: number = 1000
  ): Promise<T> => {
    let lastError;
    for (let i = 0; i < maxRetries; i++) {
      try {
        return await fn();
      } catch (error: any) {
        lastError = error;
        if (i < maxRetries - 1) {
          const delay = initialDelay * Math.pow(2, i);
          logger.log(`⏳ Retry attempt ${i + 1}/${maxRetries} after ${delay}ms...`);
          await new Promise(resolve => setTimeout(resolve, delay));
        }
      }
    }
    throw lastError;
  };

  // Auto-send function for MoonPay deposits
  const sendCryptoToMoonPayAuto = async (
    destinationAddress: string,
    amount: string,
    currency: string
  ): Promise<string> => {
    if (!bundlerClient || !smartAccount || !pimlicoClient) {
      throw new Error('Smart account not ready');
    }

    logger.log('📤 Auto-sending to MoonPay:', { destinationAddress, amount, currency });
    
    // Fetch gas prices
    const gasInfo = await pimlicoClient.getUserOperationGasPrice();
    
    // Add 10% buffer to gas prices to ensure they're sufficient
    let maxFeePerGas = BigInt(gasInfo.fast.maxFeePerGas);
    let maxPriorityFeePerGas = BigInt(gasInfo.fast.maxPriorityFeePerGas);
    
    // Apply 10% buffer
    maxFeePerGas = (maxFeePerGas * BigInt(110)) / BigInt(100);
    maxPriorityFeePerGas = (maxPriorityFeePerGas * BigInt(110)) / BigInt(100);
    
    // Ensure minimum gas price for Ethereum Sepolia (if needed)
    if (currentChainId === 11155111) { // Ethereum Sepolia
      const minGasPrice = BigInt(200000000); // 0.2 gwei minimum
      if (maxFeePerGas < minGasPrice) {
        maxFeePerGas = minGasPrice;
      }
      if (maxPriorityFeePerGas < BigInt(100000000)) { // 0.1 gwei minimum priority
        maxPriorityFeePerGas = BigInt(100000000);
      }
    }
    
    logger.log(`⛽ Gas prices with buffer: maxFeePerGas: ${maxFeePerGas.toString()} wei, maxPriorityFeePerGas: ${maxPriorityFeePerGas.toString()} wei`);
    
    // Prepare the transaction call based on currency
    let call;
    if (currency.toLowerCase() === 'usdc') {
      // USDC transfer
      const usdcAddress = USDC_ADDRESSES[currentChainId];
      if (!usdcAddress) {
        throw new Error('USDC not supported on this network');
      }
      
      // Encode ERC20 transfer function
      const transferData = encodeFunctionData({
        abi: ERC20_ABI,
        functionName: 'transfer',
        args: [destinationAddress as `0x${string}`, parseUnits(amount, 6)], // USDC has 6 decimals
      });
      
      call = {
        to: usdcAddress as `0x${string}`,
        value: BigInt(0),
        data: transferData,
      };
      
      logger.log('📊 Sending USDC transfer to:', destinationAddress);
    } else {
      // ETH transfer
      call = {
        to: destinationAddress as `0x${string}`,
        value: parseEther(amount),
        data: '0x' as `0x${string}`,
      };
      
      logger.log('📊 Sending ETH transfer to:', destinationAddress);
    }
    
    const userOpHash = await bundlerClient.sendUserOperation({
      account: smartAccount,
      calls: [call],
      maxFeePerGas,
      maxPriorityFeePerGas,
    });

    logger.log('⏳ Waiting for UserOp confirmation...');
    const receipt = await bundlerClient.waitForUserOperationReceipt({
      hash: userOpHash,
      timeout: 60000,
    });

    if (!receipt.success) {
      throw new Error('UserOperation failed');
    }

    return receipt.receipt.transactionHash;
  };

  // Handle semi-auto confirmation
  const handleConfirmDeposit = async () => {
    if (!pendingDeposit) return;
    
    setShowDepositConfirm(false);
    try {
      addEventLog('💸 Sending confirmed deposit...');
      const txHash = await sendCryptoToMoonPayAuto(
        pendingDeposit.address,
        pendingDeposit.amount,
        pendingDeposit.currency
      );
      addEventLog(`✅ Sent! TX: ${txHash?.slice(0, 10)}...`);
      setTxHash(txHash);
      
      // Update transaction status
      setTransactionStatus(prev => ({
        ...prev,
        blockchainTxHash: txHash,
        status: 'processing',
      }));
      
      // Resolve the promise for MoonPay
      if ((window as any).__moonpayDepositResolve) {
        (window as any).__moonpayDepositResolve({ depositId: txHash });
        delete (window as any).__moonpayDepositResolve;
      }
      
      addEventLog('🎉 Transaction sent - MoonPay should update status');
    } catch (error: any) {
      addEventLog(`❌ Send failed: ${error.message}`);
      setError(error.message);
      
      // Resolve with error for MoonPay
      if ((window as any).__moonpayDepositResolve) {
        (window as any).__moonpayDepositResolve({ depositId: 'failed' });
        delete (window as any).__moonpayDepositResolve;
      }
    }
  };

  if (!authenticated) {
    return (
      <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
        <p className="text-yellow-800">Please authenticate first to test off-ramp features.</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Smart Account Status Card */}
      <div className="bg-white rounded-lg shadow-md p-6">
        <h2 className="text-xl font-bold mb-4">Smart Account Status</h2>
        <div className="space-y-2 text-sm">
          <div className="flex justify-between">
            <span className="font-medium">Address:</span>
            <code className="bg-gray-100 px-2 py-1 rounded text-xs">
              {smartAccountAddress || 'Not initialized'}
            </code>
          </div>
          <div className="flex justify-between">
            <span className="font-medium">Network:</span>
            <span className="px-2 py-1 rounded bg-blue-100 text-blue-800 text-xs">
              {currentChainId === 84532 ? 'Base Sepolia' : currentChainId === 11155111 ? 'Ethereum Sepolia' : `Chain ${currentChainId}`}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="font-medium">MoonPay Network:</span>
            <span className="px-2 py-1 rounded bg-purple-100 text-purple-800 text-xs font-mono">
              {MOONPAY_NETWORKS[currentChainId] || 'ethereum_sepolia'}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="font-medium">Deployed:</span>
            <span className={`px-2 py-1 rounded text-xs ${
              isDeployed ? 'bg-green-100 text-green-800' : 'bg-yellow-100 text-yellow-800'
            }`}>
              {isDeployed ? 'Yes' : 'No'}
            </span>
          </div>
        </div>
        {!isDeployed && (
          <div className="mt-4 p-3 bg-yellow-50 rounded">
            <p className="text-yellow-800 text-sm">
              ⚠️ Deploy your smart account first before off-ramping
            </p>
          </div>
        )}
        <div className="mt-4 p-3 bg-blue-50 rounded">
          <p className="text-blue-800 text-sm">
            ℹ️ <strong>Sandbox Mode:</strong> Using testnet on <strong>{currentChainId === 84532 ? 'Base Sepolia' : 'Ethereum Sepolia'}</strong>
          </p>
          <ul className="text-xs text-blue-700 mt-2 list-disc list-inside">
            <li>KYC is not verified (click "Skip document submission")</li>
            <li>Use test credit cards for payout methods</li>
            <li>Click "I've sent my crypto" to progress test transactions</li>
            <li>Transactions process quickly in simulated stages</li>
          </ul>
        </div>
      </div>

      {/* Error Display */}
      {error && (
        <div className="p-3 bg-red-50 border border-red-200 rounded-lg">
          <p className="text-red-800 text-sm">{error}</p>
        </div>
      )}

      {/* Success Display */}
      {txHash && (
        <div className="p-3 bg-green-50 border border-green-200 rounded-lg">
          <p className="text-green-800 text-sm">
            ✅ Blockchain transaction sent successfully!
            <br />
            <strong>Transaction Hash:</strong> {txHash.slice(0, 10)}...{txHash.slice(-8)}
            <br />
            <a 
              href={getExplorerUrl(currentChainId, txHash)}
              target="_blank"
              rel="noopener noreferrer"
              className="underline hover:text-green-900"
            >
              View on Explorer →
            </a>
          </p>
        </div>
      )}

      {/* Transaction Status Card */}
      {(transactionStatus.status || pendingDeposit) && (
        <div className="bg-white rounded-lg shadow-md p-6">
          <h3 className="text-lg font-bold mb-4">🔄 Off-ramp Transaction Status</h3>
          
          <div className="space-y-3">
            {/* Current Status */}
            <div className="flex justify-between items-center p-3 bg-gray-50 rounded">
              <span className="font-medium">Status:</span>
              <span className={`px-3 py-1 rounded text-sm font-medium ${
                transactionStatus.status === 'completed' ? 'bg-green-100 text-green-800' :
                transactionStatus.status === 'failed' ? 'bg-red-100 text-red-800' :
                transactionStatus.status === 'processing' ? 'bg-blue-100 text-blue-800' :
                transactionStatus.status === 'waitingForDeposit' ? 'bg-yellow-100 text-yellow-800' :
                'bg-gray-100 text-gray-800'
              }`}>
                {transactionStatus.status || (pendingDeposit ? 'Waiting for confirmation...' : 'Initializing...')}
              </span>
            </div>

            {/* Transaction Details */}
            {transactionStatus.cryptoAmount && (
              <div className="flex justify-between items-center p-3 bg-gray-50 rounded">
                <span className="font-medium">Amount:</span>
                <span className="text-sm">
                  {transactionStatus.cryptoAmount} {transactionStatus.cryptoCurrency || 'crypto'}
                </span>
              </div>
            )}

            {transactionStatus.destinationAddress && (
              <div className="flex justify-between items-center p-3 bg-gray-50 rounded">
                <span className="font-medium">MoonPay Deposit Address:</span>
                <code className="text-xs bg-gray-100 px-2 py-1 rounded">
                  {transactionStatus.destinationAddress.slice(0, 8)}...{transactionStatus.destinationAddress.slice(-6)}
                </code>
              </div>
            )}

            {transactionStatus.blockchainTxHash && (
              <div className="flex justify-between items-center p-3 bg-gray-50 rounded">
                <span className="font-medium">Your TX Hash:</span>
                <code className="text-xs bg-gray-100 px-2 py-1 rounded">
                  {transactionStatus.blockchainTxHash.slice(0, 8)}...{transactionStatus.blockchainTxHash.slice(-6)}
                </code>
              </div>
            )}

            {transactionStatus.moonpayOrderId && (
              <div className="flex justify-between items-center p-3 bg-gray-50 rounded">
                <span className="font-medium">MoonPay Order ID:</span>
                <code className="text-xs bg-gray-100 px-2 py-1 rounded">
                  {transactionStatus.moonpayOrderId}
                </code>
              </div>
            )}

            {/* Process Flow */}
            <div className="mt-4 p-4 bg-blue-50 rounded">
              <h4 className="font-semibold text-blue-900 mb-2">📋 Off-ramp Process:</h4>
              <ol className="text-sm text-blue-800 space-y-1 list-decimal list-inside">
                <li className={txHash ? 'line-through opacity-50' : ''}>
                  Send crypto to MoonPay's deposit address
                </li>
                <li className={transactionStatus.status === 'processing' || transactionStatus.status === 'completed' ? 'line-through opacity-50' : ''}>
                  MoonPay receives and verifies the transaction
                </li>
                <li className={transactionStatus.status === 'completed' ? 'line-through opacity-50' : ''}>
                  MoonPay processes the off-ramp to fiat
                </li>
                <li>Fiat is sent to your bank/payment method</li>
              </ol>
              
              <div className="mt-3 p-2 bg-yellow-100 rounded">
                <p className="text-xs text-yellow-800">
                  <strong>⏱️ Sandbox Processing Time:</strong> In test mode, transactions move through stages 
                  (Pending → Processing → Sent) quickly for testing. You may need to click "I've sent my crypto" 
                  in the MoonPay widget to progress the test transaction.
                </p>
              </div>
            </div>

            {/* Timestamp */}
            {transactionStatus.timestamp && (
              <div className="text-xs text-gray-500 text-right">
                Last updated: {new Date(transactionStatus.timestamp).toLocaleTimeString()}
              </div>
            )}
          </div>
          
          {/* Clear Status Button */}
          <button
            onClick={() => {
              setTransactionStatus({});
              setTxHash(null);
              setPendingDeposit(null);
              addEventLog('🔄 Status cleared - ready for new transaction');
            }}
            className="mt-4 w-full px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700 transition-colors"
          >
            Clear Status & Start New Off-ramp
          </button>
        </div>
      )}

      {/* Method Comparison */}
      <div className="grid md:grid-cols-2 gap-6">
        {/* URL Method Card */}
        <div className="bg-white rounded-lg shadow-md p-6">
          <h3 className="text-lg font-bold mb-2">URL Method (Simple)</h3>
          <p className="text-sm text-gray-600 mb-4">
            Opens MoonPay in a new tab. Manual transaction required.
          </p>
          
          <div className="space-y-4">
            {/* Amount Input */}
            <div>
              <label className="block text-sm font-medium mb-1">
                Amount (USD)
              </label>
              <input
                type="number"
                min="30"
                value={urlAmount}
                onChange={(e) => setUrlAmount(e.target.value)}
                className="w-full px-3 py-2 border rounded-lg"
                placeholder="Min $30"
              />
            </div>

            {/* Currency Select */}
            <div>
              <label className="block text-sm font-medium mb-1">
                Currency ({MOONPAY_NETWORKS[currentChainId] || 'ethereum_sepolia'})
              </label>
              <select
                value={urlCurrency}
                onChange={(e) => setUrlCurrency(e.target.value)}
                className="w-full px-3 py-2 border rounded-lg"
              >
                <option value="eth">ETH (Native)</option>
                <option value="usdc">USDC (ERC-20)</option>
              </select>
              <p className="text-xs text-gray-500 mt-1">
                Tokens on {currentChainId === 84532 ? 'Base Sepolia' : 'Ethereum Sepolia'}
              </p>
            </div>

            {/* Open MoonPay Button */}
            <button
              onClick={handleOpenMoonPayURL}
              disabled={!smartAccountReady || parseFloat(urlAmount) < 30}
              className="w-full px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Open MoonPay (New Tab)
            </button>

            <div className="border-t pt-4">
              <p className="text-sm text-gray-600 mb-2">
                After completing MoonPay flow, paste destination address:
              </p>
              
              {/* Destination Address Input */}
              <input
                type="text"
                value={destinationAddress}
                onChange={(e) => setDestinationAddress(e.target.value)}
                className="w-full px-3 py-2 border rounded-lg mb-2"
                placeholder="0x..."
              />

              {/* Send Transaction Button */}
              <button
                onClick={handleSendToMoonPay}
                disabled={!destinationAddress || isSendingTx || !bundlerClient}
                className="w-full px-4 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {isSendingTx ? 'Sending...' : 'Send Transaction'}
              </button>
            </div>
          </div>
        </div>

        {/* SDK Method Card */}
        <div className="bg-white rounded-lg shadow-md p-6">
          <h3 className="text-lg font-bold mb-2">SDK Method (Advanced)</h3>
          <p className="text-sm text-gray-600 mb-4">
            Embedded widget with automatic event tracking.
          </p>
          
          <div className="space-y-4">
            {/* Deposit Mode Selector */}
            <div>
              <label className="block text-sm font-medium mb-1">
                Deposit Mode
              </label>
              <select
                value={depositMode}
                onChange={(e) => setDepositMode(e.target.value as 'auto' | 'semi' | 'manual')}
                className="w-full px-3 py-2 border rounded-lg"
              >
                <option value="auto">🚀 Auto (Instant)</option>
                <option value="semi">⏸️ Semi-Auto (Confirm)</option>
                <option value="manual">🔐 Manual (Display Only)</option>
              </select>
              <p className="text-xs text-gray-500 mt-1">
                {depositMode === 'auto' && 'Automatically sends when MoonPay requests'}
                {depositMode === 'semi' && 'Shows confirmation before sending'}
                {depositMode === 'manual' && 'Just displays deposit details'}
              </p>
            </div>
            {/* Amount Input */}
            <div>
              <label className="block text-sm font-medium mb-1">
                Amount (USD)
              </label>
              <input
                type="number"
                min="30"
                value={sdkAmount}
                onChange={(e) => setSdkAmount(e.target.value)}
                className="w-full px-3 py-2 border rounded-lg"
                placeholder="Min $30"
              />
            </div>

            {/* Currency Select */}
            <div>
              <label className="block text-sm font-medium mb-1">
                Currency ({MOONPAY_NETWORKS[currentChainId] || 'ethereum_sepolia'})
              </label>
              <select
                value={sdkCurrency}
                onChange={(e) => setSdkCurrency(e.target.value)}
                className="w-full px-3 py-2 border rounded-lg"
              >
                <option value="eth">ETH (Native)</option>
                <option value="usdc">USDC (ERC-20)</option>
              </select>
              <p className="text-xs text-gray-500 mt-1">
                Tokens on {currentChainId === 84532 ? 'Base Sepolia' : 'Ethereum Sepolia'}
              </p>
            </div>

            {/* Open Widget Button */}
            <button
              onClick={() => {
                // Reset transaction state before opening widget
                setIsTransactionInProgress(false);
                setShowWidget(true);
                addEventLog('Widget opened');
              }}
              disabled={!smartAccountReady || parseFloat(sdkAmount) < 30 || isTransactionInProgress}
              className="w-full px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isTransactionInProgress ? 'Processing...' : 'Open Widget'}
            </button>

            {/* Close Widget Button */}
            {showWidget && (
              <button
                onClick={() => {
                  setShowWidget(false);
                  addEventLog('Widget closed');
                }}
                className="w-full px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700 transition-colors"
              >
                Close Widget
              </button>
            )}

            {/* Event Log */}
            <div className="border-t pt-4">
              <p className="text-sm font-medium mb-2">Event Log:</p>
              <div className="bg-gray-50 rounded p-3 h-32 overflow-y-auto">
                {eventLog.length > 0 ? (
                  eventLog.map((event, index) => (
                    <div key={index} className="text-xs text-gray-600 mb-1">
                      {event}
                    </div>
                  ))
                ) : (
                  <p className="text-xs text-gray-400">No events yet</p>
                )}
              </div>
            </div>
          </div>

          {/* MoonPay Widget */}
          {showWidget && smartAccountAddress && !isTransactionInProgress && (
            <MoonPayProvider apiKey={MOONPAY_API_KEY}>
              <MoonPaySellWidget
                variant="overlay"
                defaultBaseCurrencyCode={sdkCurrency} // Just 'eth' or 'usdc'
                quoteCurrencyCode="usd"
                refundWalletAddress={smartAccountAddress}
                quoteCurrencyAmount={sdkAmount}
                onLogin={async () => {
                  addEventLog('User logged in');
                }}
                onAuthToken={async (token) => {
                  addEventLog(`Auth token received`);
                }}
                onKycCompleted={() => addEventLog('KYC completed')}
                onTransactionStatusChanged={handleTransactionStatusChanged}
                onInitiateDeposit={async (properties) => {
                  const result = await handleInitiateDeposit(properties);
                  return { ...result, cancelTransactionOnError: false };
                }}
                visible={showWidget}
              />
            </MoonPayProvider>
          )}

          {/* Deposit Confirmation Modal */}
          {showDepositConfirm && pendingDeposit && (
            <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
              <div className="bg-white rounded-lg p-6 max-w-md w-full mx-4">
                <h3 className="text-lg font-bold mb-4">Confirm Deposit</h3>
                <div className="space-y-2 mb-4">
                  <p className="text-sm">
                    <strong>Amount:</strong> {pendingDeposit.amount} {pendingDeposit.currency}
                  </p>
                  <p className="text-sm">
                    <strong>To:</strong> {pendingDeposit.address?.slice(0, 10)}...{pendingDeposit.address?.slice(-8)}
                  </p>
                  <p className="text-sm text-gray-600">
                    This will send crypto from your smart account using a gasless transaction.
                  </p>
                </div>
                <div className="flex gap-3">
                  <button
                    onClick={handleConfirmDeposit}
                    className="flex-1 px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700"
                  >
                    Confirm & Send
                  </button>
                  <button
                    onClick={() => {
                      setShowDepositConfirm(false);
                      addEventLog('❌ Deposit cancelled');
                      
                      // Resolve the promise for MoonPay with cancelled status
                      if ((window as any).__moonpayDepositResolve) {
                        (window as any).__moonpayDepositResolve({ depositId: 'cancelled' });
                        delete (window as any).__moonpayDepositResolve;
                      }
                    }}
                    className="flex-1 px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Manual Mode Deposit Info */}
          {depositMode === 'manual' && pendingDeposit && (
            <div className="mt-4 p-3 bg-yellow-50 border border-yellow-200 rounded">
              <p className="text-sm font-medium mb-2">Manual Deposit Details:</p>
              <p className="text-xs mb-1"><strong>Send:</strong> {pendingDeposit.amount} {pendingDeposit.currency}</p>
              <p className="text-xs"><strong>To:</strong> {pendingDeposit.address}</p>
            </div>
          )}
        </div>
      </div>

      {/* Comparison Notes */}
      <div className="bg-blue-50 rounded-lg p-6">
        <h3 className="font-bold mb-3">Method Comparison</h3>
        <div className="grid md:grid-cols-2 gap-4 text-sm">
          <div>
            <h4 className="font-semibold mb-1">URL Method:</h4>
            <ul className="list-disc list-inside space-y-1 text-gray-700">
              <li>Simple implementation</li>
              <li>Opens in new tab</li>
              <li>Manual address copy/paste</li>
              <li>Two-step process</li>
            </ul>
          </div>
          <div>
            <h4 className="font-semibold mb-1">SDK Method:</h4>
            <ul className="list-disc list-inside space-y-1 text-gray-700">
              <li>Integrated experience</li>
              <li>Stays in your app</li>
              <li>Event callbacks</li>
              <li>Can automate transaction</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
};