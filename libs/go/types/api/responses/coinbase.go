package responses

import (
	"time"

	"github.com/cyphera/cyphera-api/libs/go/db"
	"github.com/google/uuid"
)

// CoinbaseWalletResponse represents a Coinbase wallet in API responses
type CoinbaseWalletResponse struct {
	ID             uuid.UUID  `json:"id"`
	WalletID       uuid.UUID  `json:"wallet_id"`
	CoinbaseUserID uuid.UUID  `json:"coinbase_user_id"`
	CDPWalletID    *string    `json:"cdp_wallet_id,omitempty"`
	ChainID        int32      `json:"chain_id"`
	State          string     `json:"state"`
	WalletAddress  string     `json:"wallet_address"`
	NetworkID      *uuid.UUID `json:"network_id,omitempty"`
	NetworkName    string     `json:"network_name,omitempty"`
	Nickname       *string    `json:"nickname,omitempty"`
	CreatedAt      time.Time  `json:"created_at"`
	UpdatedAt      time.Time  `json:"updated_at"`
}

// CreateCoinbaseWalletResponse represents the response after creating Coinbase wallets
type CreateCoinbaseWalletResponse struct {
	UserID      string                 `json:"user_id"`
	Email       string                 `json:"email"`
	WalletCount int                    `json:"wallet_count"`
	Wallets     []db.Wallet            `json:"wallets"`
	Message     string                 `json:"message"`
}

// ListCoinbaseWalletsResponse represents the response when listing Coinbase wallets
type ListCoinbaseWalletsResponse struct {
	UserID  string                   `json:"user_id"`
	Email   string                   `json:"email"`
	Wallets []CoinbaseWalletResponse `json:"wallets"`
}

// GetCoinbaseWalletResponse represents the response when getting a specific Coinbase wallet
type GetCoinbaseWalletResponse struct {
	Wallet         db.Wallet         `json:"wallet"`
	CoinbaseWallet db.CoinbaseWallet `json:"coinbase_wallet"`
}

// CoinbaseUserResponse represents a Coinbase user in API responses
type CoinbaseUserResponse struct {
	ID          uuid.UUID  `json:"id"`
	WorkspaceID uuid.UUID  `json:"workspace_id"`
	Email       string     `json:"email"`
	CDPUserID   *string    `json:"cdp_user_id,omitempty"`
	Status      string     `json:"status"`
	CreatedAt   time.Time  `json:"created_at"`
	UpdatedAt   time.Time  `json:"updated_at"`
}