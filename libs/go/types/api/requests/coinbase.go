package requests

// CreateCoinbaseWalletRequest represents the request to create Coinbase CDP wallets
type CreateCoinbaseWalletRequest struct {
	Email         string                 `json:"email" binding:"required,email"`
	WalletAddress string                 `json:"wallet_address" binding:"required"` // The CDP wallet address from frontend
	Nickname      string                 `json:"nickname,omitempty"`                // Optional custom nickname
	Metadata      map[string]interface{} `json:"metadata,omitempty"`                // Optional metadata
}

// VerifyCoinbaseOTPRequest represents the request to verify OTP for Coinbase wallet
type VerifyCoinbaseOTPRequest struct {
	FlowID string `json:"flow_id" binding:"required"`
	OTP    string `json:"otp" binding:"required,len=6"`
}