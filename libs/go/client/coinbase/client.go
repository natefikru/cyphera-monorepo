package coinbase

import (
	"context"
	"fmt"

	"github.com/cyphera/cyphera-api/libs/go/logger"
	"go.uber.org/zap"
)

// CoinbaseClient handles interactions with Coinbase CDP
type CoinbaseClient struct {
	projectID string
	apiURL    string
}

// NewCoinbaseClient creates a new Coinbase CDP client
func NewCoinbaseClient(projectID, apiURL string) *CoinbaseClient {
	if apiURL == "" {
		apiURL = "https://api.developer.coinbase.com/platform"
	}
	return &CoinbaseClient{
		projectID: projectID,
		apiURL:    apiURL,
	}
}

// CreateUserWithWallets creates a CDP user and wallets for the given networks
// Note: In CDP, wallet creation happens on the frontend after email auth.
// This method is mainly for tracking purposes in our backend.
func (c *CoinbaseClient) CreateUserWithWallets(ctx context.Context, email string, networks []string) (*CreateWalletResponse, error) {
	logger.Log.Info("Creating CDP user with wallets",
		zap.String("email", email),
		zap.Strings("networks", networks))

	// CDP wallet creation actually happens on the frontend
	// This is just a placeholder for backend tracking
	// The actual wallet address will be retrieved from the frontend after authentication
	
	response := &CreateWalletResponse{
		User: &CDPUser{
			Email:  email,
			Status: "PENDING", // Will be updated after frontend authentication
		},
		Wallets: make([]CDPWallet, 0),
	}

	// Pre-populate expected wallets for tracking
	for _, network := range networks {
		response.Wallets = append(response.Wallets, CDPWallet{
			NetworkID: network,
			Status:    "PENDING",
		})
	}

	return response, nil
}

// ValidateProjectConfiguration validates that the CDP project is properly configured
func (c *CoinbaseClient) ValidateProjectConfiguration() error {
	if c.projectID == "" {
		return fmt.Errorf("CDP project ID is not configured")
	}
	return nil
}