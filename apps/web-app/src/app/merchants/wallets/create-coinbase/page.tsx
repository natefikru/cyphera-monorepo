'use client';

import { CDPProviderWrapper } from '@/contexts/cdp-provider';
import { CoinbaseWalletCreation } from '@/components/wallets/coinbase-wallet-creation';

export default function CreateCoinbaseWalletPage() {
  return (
    <div className="container mx-auto py-10">
      <CDPProviderWrapper>
        <CoinbaseWalletCreation />
      </CDPProviderWrapper>
    </div>
  );
}