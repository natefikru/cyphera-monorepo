/**
 * Privy test credentials helper
 * Only exposes test credentials in development or sandbox environments
 */

export interface PrivyTestCredentials {
  email: string;
  phone: string;
  otp: string;
}

/**
 * Get Privy test credentials if in development or sandbox environment
 * Returns null in production to prevent accidental exposure
 */
export function getPrivyTestCredentials(): PrivyTestCredentials | null {
  // Check if we're in development or sandbox environment
  const isDevelopment = process.env.NEXT_PUBLIC_ENVIRONMENT === 'development';
  const isSandbox = process.env.NEXT_PUBLIC_MOONPAY_ENVIRONMENT === 'sandbox';
  
  // Only expose test credentials in safe environments
  if (!isDevelopment && !isSandbox) {
    return null;
  }
  
  // Return test credentials from environment variables
  return {
    email: process.env.PRIVY_TEST_EMAIL || 'test-5418@privy.io',
    phone: process.env.PRIVY_TEST_PHONE || '+15555559034',
    otp: process.env.PRIVY_TEST_OTP || '558836',
  };
}

/**
 * Check if test credentials are available
 */
export function hasTestCredentials(): boolean {
  return getPrivyTestCredentials() !== null;
}

/**
 * Copy test credentials to clipboard as formatted text
 */
export async function copyTestCredentials(): Promise<void> {
  const creds = getPrivyTestCredentials();
  if (!creds) {
    throw new Error('Test credentials not available in this environment');
  }
  
  const text = `Email: ${creds.email}\nPhone: ${creds.phone}\nOTP: ${creds.otp}`;
  await navigator.clipboard.writeText(text);
}

/**
 * Copy individual credential to clipboard
 */
export async function copyCredential(type: 'email' | 'phone' | 'otp'): Promise<void> {
  const creds = getPrivyTestCredentials();
  if (!creds) {
    throw new Error('Test credentials not available in this environment');
  }
  
  await navigator.clipboard.writeText(creds[type]);
}