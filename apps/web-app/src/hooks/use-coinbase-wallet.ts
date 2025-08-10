'use client';

import { useCallback } from 'react';
import { useEvmAddress, useIsSignedIn, useSignOut } from '@coinbase/cdp-hooks';
import { toast } from 'sonner';

/**
 * Simplified hook for Coinbase CDP wallet operations
 * The actual wallet creation is handled by the CDP AuthButton component
 */
export function useCoinbaseWallet() {
  const { evmAddress } = useEvmAddress();
  const { isSignedIn } = useIsSignedIn();
  const { signOut } = useSignOut();

  /**
   * Sign out from CDP wallet
   */
  const signOutFromCDP = useCallback(async () => {
    try {
      await signOut();
      toast.success('Signed out from Coinbase wallet');
    } catch (error) {
      console.error('Error signing out:', error);
      toast.error('Failed to sign out');
    }
  }, [signOut]);

  return {
    // State
    walletAddress: evmAddress,
    isSignedIn,
    
    // Actions
    signOutFromCDP,
  };
}