'use client';

import { useIsInitialized, useIsSignedIn, useEvmAddress, useSignOut } from '@coinbase/cdp-hooks';
import { AuthButton } from '@coinbase/cdp-react/components/AuthButton';
import { useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Loader2, CheckCircle, Wallet, ArrowLeft } from 'lucide-react';
import { useAuthStore } from '@/store/auth';
import { coinbaseAPI } from '@/services/cyphera-api/coinbase';

/**
 * Loading component while CDP initializes
 */
function LoadingScreen() {
  return (
    <Card className="w-full max-w-md mx-auto">
      <CardContent className="flex flex-col items-center justify-center py-12">
        <Loader2 className="h-8 w-8 animate-spin text-primary mb-4" />
        <p className="text-muted-foreground">Initializing Coinbase Wallet...</p>
      </CardContent>
    </Card>
  );
}

/**
 * Sign in screen - follows the example pattern
 */
function SignInScreen() {
  const router = useRouter();
  
  return (
    <Card className="w-full max-w-md mx-auto">
      <CardHeader>
        <Button 
          variant="ghost" 
          size="sm" 
          className="w-fit mb-2"
          onClick={() => router.push('/merchants/wallets')}
        >
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back to Wallets
        </Button>
        <CardTitle>Create Coinbase Wallet</CardTitle>
        <CardDescription>
          Sign in with your email to create a secure embedded wallet
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex items-center gap-3 p-3 bg-muted rounded-lg">
          <Wallet className="h-5 w-5 text-muted-foreground" />
          <div className="flex-1">
            <p className="text-sm font-medium">Coinbase Embedded Wallet</p>
            <p className="text-xs text-muted-foreground">
              Secure wallet managed by Coinbase
            </p>
          </div>
        </div>
        
        <div className="text-sm text-muted-foreground">
          <p>After clicking Sign In:</p>
          <ul className="mt-2 ml-4 space-y-1 list-disc">
            <li>You&apos;ll be prompted to enter your email</li>
            <li>Enter the verification code sent to your email</li>
            <li>Your wallet will be created automatically</li>
          </ul>
        </div>
        
        <div className="flex justify-center pt-4">
          <AuthButton />
        </div>
      </CardContent>
    </Card>
  );
}

/**
 * Screen shown after sign in while wallet is being created
 */
function CreatingWalletScreen() {
  return (
    <Card className="w-full max-w-md mx-auto">
      <CardContent className="flex flex-col items-center justify-center py-12">
        <Loader2 className="h-8 w-8 animate-spin text-primary mb-4" />
        <p className="text-lg font-medium mb-2">Creating Your Wallet</p>
        <p className="text-sm text-muted-foreground">
          Please wait while we set up your Coinbase wallet...
        </p>
      </CardContent>
    </Card>
  );
}

/**
 * Success screen after wallet creation
 */
function WalletCreatedScreen({ address }: { address: string }) {
  const router = useRouter();
  const [countdown, setCountdown] = useState(3);
  
  useEffect(() => {
    const timer = setInterval(() => {
      setCountdown(prev => {
        if (prev <= 1) {
          clearInterval(timer);
          router.push('/merchants/wallets');
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    
    return () => clearInterval(timer);
  }, [router]);
  
  return (
    <Card className="w-full max-w-md mx-auto">
      <CardContent className="flex flex-col items-center justify-center py-12">
        <CheckCircle className="h-12 w-12 text-green-500 mb-4" />
        <p className="text-lg font-medium mb-2">Wallet Created Successfully!</p>
        <p className="text-sm text-muted-foreground mb-4">
          Your wallet address: {address.slice(0, 6)}...{address.slice(-4)}
        </p>
        <p className="text-sm text-muted-foreground">
          Redirecting to wallets page in {countdown}...
        </p>
      </CardContent>
    </Card>
  );
}

/**
 * Main component that follows the CDP example pattern
 */
export function CoinbaseWalletCreation() {
  const { isInitialized } = useIsInitialized();
  const { isSignedIn } = useIsSignedIn();
  const { evmAddress } = useEvmAddress();
  const { signOut } = useSignOut();
  const { accessToken, workspace } = useAuthStore();
  const router = useRouter();
  const [isCreatingWallet, setIsCreatingWallet] = useState(false);
  const [walletCreated, setWalletCreated] = useState(false);
  const [error, setError] = useState<string | null>(null);
  
  // Log state for debugging
  useEffect(() => {
    console.log('[CDP Creation] State:', {
      isInitialized,
      isSignedIn,
      evmAddress,
      workspaceId: workspace?.id,
      isCreatingWallet,
      walletCreated,
    });
  }, [isInitialized, isSignedIn, evmAddress, workspace?.id, isCreatingWallet, walletCreated]);
  
  // Handle wallet creation when signed in with address
  useEffect(() => {
    const createWallet = async () => {
      if (isSignedIn && evmAddress && workspace?.id && accessToken && !isCreatingWallet && !walletCreated) {
        console.log('[CDP Creation] Starting wallet creation for address:', evmAddress);
        setIsCreatingWallet(true);
        setError(null);
        
        try {
          // Check if wallet already exists
          try {
            const existingWallets = await coinbaseAPI.listWallets(workspace.id);
            console.log('[CDP Creation] Existing wallets check:', existingWallets);
            
            if (existingWallets?.wallets?.length > 0) {
              console.log('[CDP Creation] Wallet already exists');
              toast.info('Coinbase wallet already exists for this workspace');
              setWalletCreated(true);
              return;
            }
          } catch (err) {
            console.log('[CDP Creation] No existing wallets, creating new ones');
          }
          
          // Create wallets for all active networks
          console.log('[CDP Creation] Creating wallets for all networks...');
          await coinbaseAPI.createWallet(workspace.id, {
            email: 'cdp-user@coinbase.com',
            wallet_address: evmAddress,
          });
          
          console.log('[CDP Creation] Wallets created successfully');
          toast.success('Coinbase wallets created successfully for all active networks!');
          setWalletCreated(true);
          
          // Optionally redirect immediately (the WalletCreatedScreen also has a countdown)
          // Uncomment the line below if you want immediate redirect without showing the success screen
          // router.push('/merchants/wallets');
        } catch (error: any) {
          console.error('[CDP Creation] Error creating wallet:', error);
          
          if (error?.message?.includes('already exists')) {
            toast.info('Coinbase wallet already exists');
            setWalletCreated(true);
          } else {
            setError('Failed to create wallet. Please try again.');
            toast.error('Failed to create wallet');
            // Sign out to allow retry
            await signOut();
          }
        } finally {
          setIsCreatingWallet(false);
        }
      }
    };
    
    createWallet();
  }, [isSignedIn, evmAddress, workspace?.id, accessToken, isCreatingWallet, walletCreated, signOut]);
  
  // Handle navigation away
  useEffect(() => {
    const handleBeforeUnload = (e: BeforeUnloadEvent) => {
      if (isSignedIn && !walletCreated) {
        e.preventDefault();
        return 'Wallet creation in progress. Are you sure you want to leave?';
      }
    };
    
    window.addEventListener('beforeunload', handleBeforeUnload);
    return () => window.removeEventListener('beforeunload', handleBeforeUnload);
  }, [isSignedIn, walletCreated]);
  
  // Show error if present
  if (error) {
    return (
      <Card className="w-full max-w-md mx-auto">
        <CardContent className="py-8">
          <Alert variant="destructive">
            <AlertDescription>{error}</AlertDescription>
          </Alert>
          <div className="flex gap-2 mt-4">
            <Button 
              variant="outline"
              onClick={() => router.push('/merchants/wallets')}
            >
              Back to Wallets
            </Button>
            <Button onClick={() => window.location.reload()}>
              Try Again
            </Button>
          </div>
        </CardContent>
      </Card>
    );
  }
  
  // Follow the exact pattern from the example ClientApp.tsx
  if (!isInitialized) {
    return <LoadingScreen />;
  }
  
  if (!isSignedIn) {
    return <SignInScreen />;
  }
  
  if (walletCreated && evmAddress) {
    return <WalletCreatedScreen address={evmAddress} />;
  }
  
  // Signed in but creating wallet
  return <CreatingWalletScreen />;
}