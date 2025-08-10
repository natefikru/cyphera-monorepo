'use client';

import { CDPReactProvider } from '@coinbase/cdp-react/components/CDPReactProvider';
import { ReactNode, useEffect, useState } from 'react';

interface CDPProviderWrapperProps {
  children: ReactNode;
}

const CDP_CONFIG = {
  projectId: process.env.NEXT_PUBLIC_CDP_PROJECT_ID ?? '',
};

const APP_CONFIG = {
  name: 'Cyphera',
  logoUrl: '/logo.svg',
  appearance: {
    compact: true,
  },
};

// Custom theme to match Cyphera branding
const THEME_OVERRIDES: any = {
  colors: {
    primary: '#0070f3',
    secondary: '#f81ce5',
    success: '#34d399',
    error: '#ef4444',
    warning: '#f59e0b',
    info: '#3b82f6',
  },
  font: {
    family: 'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
  },
};

/**
 * CDP Provider Wrapper
 * Wraps the application with Coinbase CDP React Provider
 */
export function CDPProviderWrapper({ children }: CDPProviderWrapperProps) {
  const [isClient] = useState(true); // Start with true to render immediately
  const [shouldRenderProvider] = useState(true); // Start with true

  useEffect(() => {
    console.log('[CDP Provider] Mounting, checking environment...');
    
    // Clean up any stale CDP sessions from localStorage
    if (typeof window !== 'undefined') {
      console.log('[CDP Provider] Client-side environment detected');
      console.log('[CDP Provider] Project ID:', CDP_CONFIG.projectId);
      
      try {
        // Clear any existing CDP auth data that might be corrupted
        const cdpKeys = Object.keys(localStorage).filter(key => 
          key.includes('cdp') || 
          key.includes('coinbase') || 
          key.includes('CDP') ||
          key.includes('embedded-wallet')
        );
        
        console.log('[CDP Provider] Found CDP-related localStorage keys:', cdpKeys);
        
        // Only clear if there are issues (optional - can be more selective)
        cdpKeys.forEach(key => {
          try {
            const value = localStorage.getItem(key);
            // Check if the value seems corrupted or expired
            if (value && (value.includes('error') || value.includes('expired'))) {
              console.log(`[CDP Provider] Clearing potentially corrupted CDP data: ${key}`);
              localStorage.removeItem(key);
            }
          } catch (e) {
            console.error(`[CDP Provider] Error checking CDP storage key ${key}:`, e);
          }
        });
        
        // Clear session storage as well
        const sessionKeys = Object.keys(sessionStorage).filter(key => 
          key.includes('cdp') || 
          key.includes('coinbase') || 
          key.includes('CDP')
        );
        
        console.log('[CDP Provider] Found CDP-related sessionStorage keys:', sessionKeys);
        
        sessionKeys.forEach(key => {
          try {
            const value = sessionStorage.getItem(key);
            if (value && (value.includes('error') || value.includes('expired'))) {
              console.log(`[CDP Provider] Clearing potentially corrupted CDP session data: ${key}`);
              sessionStorage.removeItem(key);
            }
          } catch (e) {
            console.error(`[CDP Provider] Error checking CDP session key ${key}:`, e);
          }
        });
        
        console.log('[CDP Provider] Storage cleanup complete');
      } catch (error) {
        console.error('[CDP Provider] Error cleaning up CDP storage:', error);
      }
    }
  }, []);

  // Only render the provider if we have a project ID configured and we're on the client
  if (!CDP_CONFIG.projectId || !isClient || !shouldRenderProvider) {
    if (!CDP_CONFIG.projectId && isClient) {
      console.warn('[CDP Provider] CDP Project ID not configured - Coinbase wallet features disabled');
    } else if (!isClient) {
      console.log('[CDP Provider] Waiting for client-side rendering');
    } else if (!shouldRenderProvider) {
      console.log('[CDP Provider] Waiting for provider to be ready');
    }
    return <>{children}</>;
  }

  console.log('[CDP Provider] Rendering CDPReactProvider with config:', {
    projectId: CDP_CONFIG.projectId,
    appName: APP_CONFIG.name,
  });

  return (
    <CDPReactProvider 
      config={{
        ...CDP_CONFIG,
      }} 
      app={APP_CONFIG} 
      theme={THEME_OVERRIDES}
    >
      {children}
    </CDPReactProvider>
  );
}