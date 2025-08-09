'use client';

import React from 'react';
import { usePrivy } from '@privy-io/react-auth';
import { WalletDashboard } from '@/components/wallet/wallet-dashboard';

export const PrivyWalletTest: React.FC = () => {
  const { authenticated } = usePrivy();

  if (!authenticated) {
    return (
      <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
        <p className="text-yellow-800">Please authenticate first to view wallet features.</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Wallet Dashboard - Main Component */}
      <WalletDashboard />
      
      {/* Additional Wallet Info */}
      <div className="bg-blue-50 rounded-lg p-4">
        <h3 className="font-semibold text-blue-900 mb-2">ℹ️ Wallet Features</h3>
        <ul className="text-sm text-blue-800 space-y-1 list-disc list-inside">
          <li>View wallet balance across multiple networks</li>
          <li>Send transactions with gasless support</li>
          <li>View transaction history</li>
          <li>Switch between networks</li>
          <li>Manage smart account operations</li>
        </ul>
      </div>
    </div>
  );
};