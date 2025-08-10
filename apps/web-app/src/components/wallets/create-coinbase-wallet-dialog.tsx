'use client';

import { useState, useEffect, useRef, useCallback } from 'react';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { AuthButton } from '@coinbase/cdp-react/components/AuthButton';
import { useEvmAddress, useIsSignedIn, useSignOut, useIsInitialized } from '@coinbase/cdp-hooks';
import { useRouter } from 'next/navigation';
import { toast } from 'sonner';
import { useWorkspace } from '@/hooks/use-workspace';
import { useAuthStore } from '@/store/auth';
import { useCDPConfig } from '@/hooks/use-cdp-config';
import { coinbaseAPI } from '@/services/cyphera-api/coinbase';
import { Wallet, AlertCircle, RefreshCw } from 'lucide-react';
import { Alert, AlertDescription } from '@/components/ui/alert';

interface CreateCoinbaseWalletDialogProps {
  isOpen: boolean;
  onOpenChange: (open: boolean) => void;
  onWalletCreated?: () => Promise<void>;
}

export function CreateCoinbaseWalletDialog({
  isOpen,
  onOpenChange,
  onWalletCreated,
}: CreateCoinbaseWalletDialogProps) {
  const router = useRouter();
  const { workspace } = useWorkspace();
  const { accessToken } = useAuthStore();
  const { evmAddress } = useEvmAddress();
  const { isSignedIn } = useIsSignedIn();
  const { isInitialized } = useIsInitialized();
  const { signOut } = useSignOut();
  const cdpConfig = useCDPConfig();
  const authButtonRef = useRef<HTMLDivElement>(null);
  const [hasTriggered, setHasTriggered] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [previousSignInState, setPreviousSignInState] = useState(false);
  const [authError, setAuthError] = useState<string | null>(null);
  const [retryCount, setRetryCount] = useState(0);
  const authTimeoutRef = useRef<NodeJS.Timeout>();
  
  // Log CDP state for debugging
  useEffect(() => {
    console.log('[CDP Dialog] State:', {
      isInitialized,
      isSignedIn,
      evmAddress,
      hasTriggered,
      isProcessing,
      cdpConfigured: cdpConfig.isConfigured,
    });
  }, [isInitialized, isSignedIn, evmAddress, hasTriggered, isProcessing, cdpConfig.isConfigured]);

  // Clean up any existing CDP session when dialog opens
  useEffect(() => {
    if (isOpen) {
      console.log('[CDP Dialog] Dialog opened, resetting state');
      console.log('[CDP Dialog] Current CDP state:', { isInitialized, isSignedIn, evmAddress });
      
      // Reset state when dialog opens
      setAuthError(null);
      setRetryCount(0);
      setHasTriggered(false);
      setIsProcessing(false);
      
      // Clear any existing timeout
      if (authTimeoutRef.current) {
        clearTimeout(authTimeoutRef.current);
      }
      
      // If signed in but no wallet, sign out to start fresh
      if (isSignedIn && !evmAddress) {
        console.log('[CDP Dialog] Signed in but no wallet address, signing out to start fresh');
        signOut().catch(error => {
          console.error('[CDP Dialog] Error signing out during cleanup:', error);
        });
      }
    }
    
    // Cleanup on unmount
    return () => {
      if (authTimeoutRef.current) {
        clearTimeout(authTimeoutRef.current);
      }
    };
  }, [isOpen, isSignedIn, evmAddress, signOut]);

  // Handle wallet creation when user signs in with CDP
  useEffect(() => {
    const handleWalletCreation = async () => {
      console.log('[CDP Dialog] Wallet creation check:', {
        previousSignInState,
        isSignedIn,
        evmAddress,
        workspaceId: workspace?.id,
        hasAccessToken: !!accessToken,
        hasTriggered,
      });
      
      // Only proceed if we just signed in (transition from false to true)
      if (!previousSignInState && isSignedIn && evmAddress && workspace?.id && accessToken && hasTriggered) {
        console.log('[CDP Dialog] Starting wallet creation process');
        setIsProcessing(true);
        
        try {
          console.log('[CDP Dialog] Checking for existing wallets');
          // Try to list existing wallets first
          try {
            const existingWallets = await coinbaseAPI.listWallets(workspace.id);
            console.log('[CDP Dialog] Existing wallets response:', existingWallets);
            
            if (existingWallets && existingWallets.wallets && existingWallets.wallets.length > 0) {
              // Wallets already exist, no need to create
              console.log('[CDP Dialog] Wallets already exist, skipping creation');
              toast.info('Coinbase wallet already exists for this workspace');
              onOpenChange(false);
              setHasTriggered(false);
              setIsProcessing(false);
              return;
            }
          } catch (error: any) {
            // If listing fails with 404, it means no wallets exist yet
            console.log('[CDP Dialog] No existing wallets found (expected), creating new ones');
            console.log('[CDP Dialog] List error details:', error);
            
            // Check if it's a CDP authentication error
            if (error?.response?.status === 401 || error?.response?.status === 403) {
              setAuthError('Authentication failed. Please try signing in again.');
              setHasTriggered(false);
              await signOut().catch(console.error);
              return;
            }
          }

          // Create wallets in backend for all active networks
          console.log('[CDP Dialog] Creating wallets with address:', evmAddress);
          
          await coinbaseAPI.createWallet(workspace.id, {
            email: 'cdp-user@coinbase.com', // Placeholder email since CDP doesn't expose it
            wallet_address: evmAddress,
          });

          console.log('[CDP Dialog] Wallets created successfully');
          toast.success('Coinbase wallets created successfully for all active networks!');
          
          // Close dialog
          onOpenChange(false);
          setHasTriggered(false);
          
          if (onWalletCreated) {
            await onWalletCreated();
          } else {
            router.refresh();
          }
        } catch (error: any) {
          console.error('[CDP Dialog] Error creating wallets in backend:', error);
          console.error('[CDP Dialog] Error details:', {
            message: error?.message,
            response: error?.response,
            status: error?.response?.status,
          });
          
          // Clear auth timeout
          if (authTimeoutRef.current) {
            clearTimeout(authTimeoutRef.current);
          }
          
          if (error instanceof Error && error.message.includes('already exists')) {
            toast.info('Coinbase wallet already exists for this workspace');
            onOpenChange(false);
          } else if (error?.response?.status === 500 || error?.response?.status === 503) {
            setAuthError('Coinbase service is temporarily unavailable. Please try again later.');
            setRetryCount(prev => prev + 1);
          } else {
            setAuthError('Failed to create wallet. Please try again.');
            setRetryCount(prev => prev + 1);
          }
          
          setHasTriggered(false);
        } finally {
          setIsProcessing(false);
        }
      }
    };

    handleWalletCreation();
    setPreviousSignInState(isSignedIn);
  }, [isSignedIn, evmAddress, workspace?.id, accessToken, onWalletCreated, onOpenChange, router, hasTriggered, previousSignInState, signOut]);

  const handleContinue = useCallback(() => {
    console.log('[CDP Dialog] Continue button clicked');
    console.log('[CDP Dialog] CDP initialized:', isInitialized);
    
    if (!isInitialized) {
      console.error('[CDP Dialog] CDP not initialized yet');
      setAuthError('CDP is still initializing. Please wait a moment and try again.');
      return;
    }
    
    // Clear any previous errors
    setAuthError(null);
    
    // Find and click the hidden AuthButton
    const authButton = authButtonRef.current?.querySelector('button');
    console.log('[CDP Dialog] AuthButton found:', !!authButton);
    
    if (authButton) {
      setHasTriggered(true);
      console.log('[CDP Dialog] Triggering CDP authentication');
      
      // Set a timeout for authentication
      authTimeoutRef.current = setTimeout(() => {
        if (!isSignedIn) {
          console.log('[CDP Dialog] Authentication timeout reached');
          setAuthError('Authentication timed out. Please try again.');
          setHasTriggered(false);
          setRetryCount(prev => prev + 1);
        }
      }, 60000); // 60 second timeout
      
      try {
        authButton.click();
        console.log('[CDP Dialog] AuthButton clicked successfully');
      } catch (error) {
        console.error('[CDP Dialog] Error triggering CDP auth:', error);
        setAuthError('Failed to launch authentication. Please try again.');
        setHasTriggered(false);
      }
    } else {
      console.error('[CDP Dialog] AuthButton not found in DOM');
      setAuthError('Authentication component not ready. Please try again.');
      toast.error('Unable to launch Coinbase authentication. Please try again.');
    }
  }, [isSignedIn, isInitialized]);
  
  const handleRetry = useCallback(() => {
    // Clear error and retry
    setAuthError(null);
    setHasTriggered(false);
    setIsProcessing(false);
    
    // If we've retried too many times, suggest refreshing
    if (retryCount >= 3) {
      toast.error('Authentication failing repeatedly. Please refresh the page and try again.');
      return;
    }
    
    // Small delay before retry to ensure clean state
    setTimeout(() => {
      handleContinue();
    }, 500);
  }, [retryCount, handleContinue]);

  const handleClose = () => {
    // Clear timeout if exists
    if (authTimeoutRef.current) {
      clearTimeout(authTimeoutRef.current);
    }
    
    setHasTriggered(false);
    setIsProcessing(false);
    setAuthError(null);
    setRetryCount(0);
    onOpenChange(false);
  };

  return (
    <>
      <Dialog open={isOpen} onOpenChange={handleClose}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Create Coinbase Wallet</DialogTitle>
            <DialogDescription>
              Create a Coinbase embedded wallet to manage your crypto subscriptions across all supported networks.
            </DialogDescription>
          </DialogHeader>
          
          <div className="flex flex-col gap-4 py-4">
            <div className="flex items-center gap-3 p-3 bg-muted rounded-lg">
              <Wallet className="h-5 w-5 text-muted-foreground" />
              <div className="flex-1">
                <p className="text-sm font-medium">Coinbase Embedded Wallet</p>
                <p className="text-xs text-muted-foreground">
                  Sign in with your email to create a secure wallet
                </p>
              </div>
            </div>
            
            {!isInitialized && cdpConfig.isConfigured ? (
              <Alert>
                <AlertCircle className="h-4 w-4" />
                <AlertDescription>
                  CDP SDK is initializing... Please wait.
                </AlertDescription>
              </Alert>
            ) : !cdpConfig.isConfigured && !cdpConfig.isValidating ? (
              <Alert variant="destructive">
                <AlertCircle className="h-4 w-4" />
                <AlertDescription>
                  {cdpConfig.error || 'CDP is not properly configured. Please contact support.'}
                </AlertDescription>
              </Alert>
            ) : authError ? (
              <Alert variant="destructive">
                <AlertCircle className="h-4 w-4" />
                <AlertDescription className="flex items-center justify-between">
                  <span>{authError}</span>
                  {retryCount < 3 && (
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={handleRetry}
                      className="ml-2"
                    >
                      <RefreshCw className="h-3 w-3 mr-1" />
                      Retry
                    </Button>
                  )}
                </AlertDescription>
              </Alert>
            ) : !hasTriggered ? (
              <div className="text-sm text-muted-foreground">
                <p>After clicking Continue:</p>
                <ul className="mt-2 ml-4 space-y-1 list-disc">
                  <li>You&apos;ll be prompted to sign in with your email</li>
                  <li>Enter the verification code sent to your email</li>
                  <li>Your wallet will be created automatically</li>
                </ul>
              </div>
            ) : isProcessing ? (
              <Alert>
                <AlertCircle className="h-4 w-4" />
                <AlertDescription>
                  Processing wallet creation... Please wait.
                </AlertDescription>
              </Alert>
            ) : (
              <Alert>
                <AlertCircle className="h-4 w-4" />
                <AlertDescription>
                  Please complete the authentication in the popup window.
                  {retryCount > 0 && ` (Attempt ${retryCount + 1})`}
                </AlertDescription>
              </Alert>
            )}
          </div>

          <DialogFooter>
            <Button 
              variant="outline" 
              onClick={handleClose}
              disabled={isProcessing}
            >
              Cancel
            </Button>
            <Button 
              onClick={handleContinue}
              disabled={hasTriggered || isProcessing || !cdpConfig.isConfigured || cdpConfig.isValidating || !isInitialized}
            >
              {!isInitialized ? 'Initializing...' : cdpConfig.isValidating ? 'Loading...' : hasTriggered ? 'Authenticating...' : retryCount > 0 ? 'Try Again' : 'Continue'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Hidden AuthButton that gets triggered - only render when dialog is open and CDP is initialized */}
      {isOpen && isInitialized && (
        <div 
          ref={authButtonRef}
          style={{ 
            position: 'fixed',
            left: '-9999px',
            top: '-9999px',
            width: '1px',
            height: '1px',
            overflow: 'hidden',
            visibility: 'hidden',
            pointerEvents: 'none',
            zIndex: -1
          }}
          aria-hidden="true"
        >
          <AuthButton />
        </div>
      )}
    </>
  );
}