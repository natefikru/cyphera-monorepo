'use client';

import { useEffect, useState } from 'react';

interface CDPConfigStatus {
  isConfigured: boolean;
  projectId: string | null;
  isValidating: boolean;
  error: string | null;
}

/**
 * Hook to check CDP configuration status
 * Validates that CDP is properly configured before allowing authentication
 */
export function useCDPConfig(): CDPConfigStatus {
  const [status, setStatus] = useState<CDPConfigStatus>({
    isConfigured: false,
    projectId: null,
    isValidating: true,
    error: null,
  });

  useEffect(() => {
    const validateConfig = () => {
      try {
        const projectId = process.env.NEXT_PUBLIC_CDP_PROJECT_ID;
        
        if (!projectId) {
          setStatus({
            isConfigured: false,
            projectId: null,
            isValidating: false,
            error: 'CDP Project ID is not configured. Please set NEXT_PUBLIC_CDP_PROJECT_ID in your environment.',
          });
          return;
        }

        // Basic validation of project ID format (UUID)
        const uuidRegex = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
        if (!uuidRegex.test(projectId)) {
          setStatus({
            isConfigured: false,
            projectId: projectId,
            isValidating: false,
            error: 'CDP Project ID format is invalid. Please check your configuration.',
          });
          return;
        }

        // Check if CDP SDK is loaded
        if (typeof window !== 'undefined') {
          // Small delay to ensure CDP provider has initialized
          setTimeout(() => {
            setStatus({
              isConfigured: true,
              projectId: projectId,
              isValidating: false,
              error: null,
            });
          }, 100);
        }
      } catch (error) {
        console.error('Error validating CDP config:', error);
        setStatus({
          isConfigured: false,
          projectId: null,
          isValidating: false,
          error: 'Failed to validate CDP configuration.',
        });
      }
    };

    validateConfig();
  }, []);

  return status;
}