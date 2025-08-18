'use client';

import { ReactNode, useState, useEffect } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

// Web3Auth imports
import { Web3AuthProvider, type Web3AuthContextConfig } from '@web3auth/modal/react';
import { WagmiProvider } from '@web3auth/modal/react/wagmi'; // Use Web3Auth's Wagmi provider
import { WEB3AUTH_NETWORK } from '@web3auth/modal';

import { getAllNetworkConfigs, getPimlicoUrls } from '@/lib/web3/dynamic-networks';
import { logger } from '@/lib/core/logger/logger-utils';

// Create a TanStack Query client
const queryClient = new QueryClient();

// Web3Auth configuration
const clientId = process.env.NEXT_PUBLIC_WEB3AUTH_CLIENT_ID || '';
const pimlicoApiKey = process.env.NEXT_PUBLIC_PIMLICO_API_KEY || '';

// Get Web3Auth network from environment variable
const getWeb3AuthNetwork = () => {
  const network = process.env.NEXT_PUBLIC_WEB3AUTH_NETWORK || 'SAPPHIRE_MAINNET';
  
  // Map string to Web3Auth network constant
  switch (network.toUpperCase()) {
    case 'MAINNET':
      return WEB3AUTH_NETWORK.MAINNET;
    case 'TESTNET':
      return WEB3AUTH_NETWORK.TESTNET;
    case 'CYAN':
      return WEB3AUTH_NETWORK.CYAN;
    case 'AQUA':
      return WEB3AUTH_NETWORK.AQUA;
    case 'SAPPHIRE_DEVNET':
      return WEB3AUTH_NETWORK.SAPPHIRE_DEVNET;
    case 'SAPPHIRE_MAINNET':
      return WEB3AUTH_NETWORK.SAPPHIRE_MAINNET;
    default:
      logger.warn(`⚠️ Unknown Web3Auth network: ${network}, falling back to SAPPHIRE_MAINNET`);
      return WEB3AUTH_NETWORK.SAPPHIRE_MAINNET;
  }
};

const web3AuthNetwork = getWeb3AuthNetwork();
logger.log(`🔐 Using Web3Auth network: ${process.env.NEXT_PUBLIC_WEB3AUTH_NETWORK || 'SAPPHIRE_MAINNET'}`);

if (!pimlicoApiKey) {
  logger.warn('⚠️ NEXT_PUBLIC_PIMLICO_API_KEY is not set. Account Abstraction features will be disabled.');
}

interface Web3ProviderProps {
  children: ReactNode;
}

export function Web3Provider({ children }: Web3ProviderProps) {
  const [web3AuthConfig, setWeb3AuthConfig] = useState<Web3AuthContextConfig | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  useEffect(() => {
    async function initializeNetworks() {
      try {
        logger.log('🔄 Loading dynamic network configuration...');

        // Get all network configs
        const networkConfigs = await getAllNetworkConfigs();

        // Build Web3Auth account abstraction configuration
        // Log all available networks
        console.log('🔍 [web3-provider] All network configs:', Array.from(networkConfigs.entries()).map(([id, config]) => ({
          chainId: id,
          name: config.chain.name,
          isPimlicoSupported: config.isPimlicoSupported
        })));

        const accountAbstractionChains = pimlicoApiKey
          ? Array.from(networkConfigs.values())
              .filter((config) => {
                const pimlicoUrls = getPimlicoUrls(config.chain.id, pimlicoApiKey);
                return config.isPimlicoSupported && pimlicoUrls !== null;
              })
              .map((config) => {
                const pimlicoUrls = getPimlicoUrls(config.chain.id, pimlicoApiKey)!;

                return {
                  chainId: `0x${config.chain.id.toString(16)}`,
                  bundlerConfig: {
                    url: pimlicoUrls.bundlerUrl,
                  },
                  paymasterConfig: {
                    url: pimlicoUrls.paymasterUrl,
                  },
                };
              })
          : [];

        console.log('🔍 [web3-provider] Account abstraction chains:', accountAbstractionChains);
        
        logger.log('🔍 Account Abstraction configuration:', {
          pimlicoApiKeySet: !!pimlicoApiKey,
          supportedChains: accountAbstractionChains.map(c => parseInt(c.chainId, 16)),
          totalNetworks: networkConfigs.size,
        });

        // Get the first network to use as default
        const firstNetwork = Array.from(networkConfigs.values())[0];
        const defaultChainId = firstNetwork ? `0x${firstNetwork.chain.id.toString(16)}` : undefined;
        
        // Build chains array for Web3Auth from our network configs
        const chains = Array.from(networkConfigs.values()).map(config => ({
          chainNamespace: "eip155" as const,
          chainId: `0x${config.chain.id.toString(16)}`,
          rpcTarget: config.rpcUrl,
          displayName: config.chain.name,
          blockExplorerUrl: config.chain.blockExplorers?.default?.url || "",
          ticker: config.chain.nativeCurrency?.symbol || "ETH",
          tickerName: config.chain.nativeCurrency?.name || "Ether",
          decimals: config.chain.nativeCurrency?.decimals || 18,
          logo: config.logoUrl || "https://images.web3auth.io/eth-logo.svg", // Use network logo or default ETH logo
        }));
        
        console.log('🔍 [web3-provider] Setting Web3Auth configuration:', {
          defaultChainId,
          defaultChainName: firstNetwork?.chain.name,
          totalChains: chains.length,
          chains: chains.map(c => ({ chainId: c.chainId, name: c.displayName }))
        });

        // Create Web3Auth configuration
        const web3AuthContextConfig: Web3AuthContextConfig = {
          web3AuthOptions: {
            clientId,
            web3AuthNetwork, // Use network from environment variable
            ssr: false,
            // Set defaultChainId to ensure the RPC provider starts with the correct chain
            ...(defaultChainId && { defaultChainId }),
            // Provide all available chains configuration
            ...(chains.length > 0 && { chains }),
            // Add account abstraction configuration if we have chains
            ...(accountAbstractionChains.length > 0 && {
              accountAbstractionConfig: {
                chains: accountAbstractionChains,
              },
            }),
            // Configure UI to prioritize non-MetaMask login methods for seamless signing
            uiConfig: {
              appName: 'Cyphera',
              loginMethodsOrder: [
                'google',
                'facebook', 
                'twitter',
                'discord',
                'email_passwordless',
                'sms_passwordless',
                'apple',
                'github',
                'linkedin',
                'reddit',
                'twitch',
                // Put external wallets last to encourage embedded wallet usage
                'metamask',
                'wallet_connect_v2'
              ],
              defaultLanguage: 'en',
              modalZIndex: '2147483647',
              // Customize the modal appearance
              theme: {
                primary: '#4F46E5', // Indigo color to match your branding
              }
            },
          },
        };

        setWeb3AuthConfig(web3AuthContextConfig);
        logger.log('✅ Dynamic network configuration loaded successfully');
      } catch (err) {
        logger.error('❌ Failed to initialize networks:', err);
        setError(err as Error);

        // Fallback to minimal configuration
        const fallbackConfig: Web3AuthContextConfig = {
          web3AuthOptions: {
            clientId,
            web3AuthNetwork, // Use network from environment variable
            ssr: false,
          },
        };

        setWeb3AuthConfig(fallbackConfig);
      } finally {
        setIsLoading(false);
      }
    }

    initializeNetworks();
  }, []);

  if (isLoading || !web3AuthConfig) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-600 mx-auto mb-4"></div>
          <p className="text-gray-600 dark:text-gray-400">Loading network configuration...</p>
        </div>
      </div>
    );
  }

  if (error) {
    logger.warn('⚠️ Network initialization error:', { error: error.message });
  }

  return (
    <QueryClientProvider client={queryClient}>
      <Web3AuthProvider config={web3AuthConfig}>
        <WagmiProvider>{children}</WagmiProvider>
      </Web3AuthProvider>
    </QueryClientProvider>
  );
}
