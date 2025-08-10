package coinbase

import "time"

// CDPUser represents a Coinbase CDP user
type CDPUser struct {
	ID        string    `json:"id"`
	Email     string    `json:"email"`
	Status    string    `json:"status"`
	CreatedAt time.Time `json:"created_at"`
}

// CDPWallet represents a Coinbase CDP wallet
type CDPWallet struct {
	Address   string `json:"address"`
	ChainID   int32  `json:"chain_id"`
	NetworkID string `json:"network_id"`
	Status    string `json:"status"`
}

// CreateWalletRequest represents the request to create a CDP wallet
type CreateWalletRequest struct {
	Email       string `json:"email"`
	WorkspaceID string `json:"workspace_id"`
}

// CreateWalletResponse represents the response from creating a CDP wallet
type CreateWalletResponse struct {
	User    *CDPUser    `json:"user"`
	Wallets []CDPWallet `json:"wallets"`
}

// NetworkMapping maps CDP network names to our internal network types
var NetworkMapping = map[string]string{
	"base-sepolia":     "BASE-SEPOLIA",
	"base":             "BASE",
	"ethereum-sepolia": "ETH-SEPOLIA",
	"ethereum":         "ETH",
	"arbitrum-sepolia": "ARB-SEPOLIA",
	"arbitrum":         "ARB",
	"optimism-sepolia": "OP-SEPOLIA",
	"optimism":         "OP",
	"polygon-amoy":     "MATIC-AMOY",
	"polygon":          "MATIC",
}

// IsCDPSupportedNetwork checks if a network is supported by CDP
func IsCDPSupportedNetwork(circleNetworkType string) bool {
	supportedNetworks := map[string]bool{
		"BASE-SEPOLIA": true,
		"BASE":         true,
		"ETH-SEPOLIA":  true,
		"ETH":          true,
		"ARB-SEPOLIA":  true,
		"ARB":          true,
		"OP-SEPOLIA":   true,
		"OP":           true,
		"MATIC-AMOY":   true,
		"MATIC":        true,
	}
	return supportedNetworks[circleNetworkType]
}