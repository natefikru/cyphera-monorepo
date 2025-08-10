export interface CreateCoinbaseWalletRequest {
  email: string;
  wallet_address: string;
  nickname?: string;
  metadata?: Record<string, any>;
}

export interface CoinbaseWallet {
  id: string;
  wallet_id: string;
  coinbase_user_id: string;
  cdp_wallet_id?: string;
  chain_id: number;
  state: string;
  wallet_address?: string;
  network_id?: string;
  nickname?: string;
}

export interface CoinbaseWalletResponse {
  user_id: string;
  email: string;
  wallet_count: number;
  wallets: any[];
  message: string;
}

export interface ListCoinbaseWalletsResponse {
  user_id: string;
  email: string;
  wallets: CoinbaseWallet[];
}

export class CoinbaseAPI {
  /**
   * Create Coinbase wallets for all active networks
   * This calls the Next.js API route which handles authentication on the server
   */
  async createWallet(
    workspaceId: string,
    data: CreateCoinbaseWalletRequest
  ): Promise<CoinbaseWalletResponse> {
    const response = await fetch(`/api/coinbase/wallets/${workspaceId}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(data),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.error || 'Failed to create Coinbase wallet');
    }

    return response.json();
  }

  /**
   * List all Coinbase wallets for a workspace
   * This calls the Next.js API route which handles authentication on the server
   */
  async listWallets(workspaceId: string): Promise<ListCoinbaseWalletsResponse> {
    const response = await fetch(`/api/coinbase/wallets/${workspaceId}`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.error || 'Failed to list Coinbase wallets');
    }

    return response.json();
  }

  /**
   * Get a specific Coinbase wallet
   * This calls the Next.js API route which handles authentication on the server
   */
  async getWallet(workspaceId: string, walletId: string): Promise<any> {
    const response = await fetch(`/api/coinbase/wallets/${workspaceId}/${walletId}`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.error || 'Failed to get Coinbase wallet');
    }

    return response.json();
  }

  /**
   * Delete a Coinbase wallet
   * This calls the Next.js API route which handles authentication on the server
   */
  async deleteWallet(walletId: string): Promise<void> {
    const response = await fetch(`/api/coinbase/wallets/${walletId}`, {
      method: 'DELETE',
      headers: {
        'Content-Type': 'application/json',
      },
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.error || 'Failed to delete Coinbase wallet');
    }
  }
}

export const coinbaseAPI = new CoinbaseAPI();