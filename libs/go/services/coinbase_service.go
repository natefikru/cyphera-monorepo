package services

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"

	"github.com/cyphera/cyphera-api/libs/go/client/coinbase"
	"github.com/cyphera/cyphera-api/libs/go/db"
	"github.com/cyphera/cyphera-api/libs/go/helpers"
	"github.com/cyphera/cyphera-api/libs/go/logger"
	"github.com/cyphera/cyphera-api/libs/go/types/api/requests"
	"github.com/cyphera/cyphera-api/libs/go/types/api/responses"
	"github.com/google/uuid"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgtype"
	"github.com/jackc/pgx/v5/pgxpool"
	"go.uber.org/zap"
)

// CoinbaseService handles all Coinbase CDP wallet operations
type CoinbaseService struct {
	db     *db.Queries
	dbPool *pgxpool.Pool
}

// NewCoinbaseService creates a new instance of CoinbaseService
func NewCoinbaseService(db *db.Queries, dbPool *pgxpool.Pool) *CoinbaseService {
	return &CoinbaseService{
		db:     db,
		dbPool: dbPool,
	}
}

// CheckExistingUser checks if a Coinbase user already exists for the workspace
func (s *CoinbaseService) CheckExistingUser(ctx context.Context, workspaceID uuid.UUID) (*db.CoinbaseUser, error) {
	user, err := s.db.GetCoinbaseUserByWorkspaceID(ctx, workspaceID)
	if err != nil {
		if errors.Is(err, pgx.ErrNoRows) {
			return nil, nil // No existing user
		}
		return nil, fmt.Errorf("failed to check existing Coinbase user: %w", err)
	}
	return &user, nil
}

// GetActiveNetworks retrieves all active CDP-supported networks
func (s *CoinbaseService) GetActiveNetworks(ctx context.Context) ([]db.Network, error) {
	// Get all active networks
	networks, err := s.db.ListActiveNetworks(ctx)
	if err != nil {
		return nil, fmt.Errorf("failed to fetch active networks: %w", err)
	}

	// Filter for CDP-supported networks
	var cdpNetworks []db.Network
	for _, network := range networks {
		if network.NetworkType == db.NetworkTypeEvm && coinbase.IsCDPSupportedNetwork(string(network.CircleNetworkType)) {
			cdpNetworks = append(cdpNetworks, network)
		}
	}

	return cdpNetworks, nil
}

// CreateWallets creates Coinbase wallets for all active CDP-supported networks
func (s *CoinbaseService) CreateWallets(ctx context.Context, workspaceID uuid.UUID, req requests.CreateCoinbaseWalletRequest) (*responses.CreateCoinbaseWalletResponse, error) {
	// Check if user already exists
	existingUser, err := s.CheckExistingUser(ctx, workspaceID)
	if err != nil {
		return nil, err
	}
	if existingUser != nil {
		return nil, fmt.Errorf("Coinbase wallet already exists for this workspace")
	}

	// Get active CDP networks
	cdpNetworks, err := s.GetActiveNetworks(ctx)
	if err != nil {
		return nil, err
	}
	if len(cdpNetworks) == 0 {
		return nil, fmt.Errorf("no active CDP-supported networks configured")
	}

	logger.Log.Info("Creating CDP wallets for networks",
		zap.String("workspace_id", workspaceID.String()),
		zap.String("email", req.Email),
		zap.Int("network_count", len(cdpNetworks)))

	var createdWallets []db.Wallet
	var coinbaseUser db.CoinbaseUser

	// Execute within transaction
	err = helpers.WithTransaction(ctx, s.dbPool, func(tx pgx.Tx) error {
		qtx := s.db.WithTx(tx)

		// Create Coinbase user entry
		coinbaseUser, err = qtx.CreateCoinbaseUser(ctx, db.CreateCoinbaseUserParams{
			WorkspaceID: workspaceID,
			Email:       req.Email,
			CdpUserID:   pgtype.Text{Valid: false}, // Will be updated when we get CDP user ID
			Status:      "ENABLED",
		})
		if err != nil {
			return fmt.Errorf("failed to create Coinbase user: %w", err)
		}

		// Create wallet entries for each CDP-supported network
		for _, network := range cdpNetworks {
			// Generate default nickname if not provided
			nickname := req.Nickname
			if nickname == "" {
				nickname = "Coinbase Wallet"
			}
			
			logger.Log.Info("Creating wallet with nickname",
				zap.String("req_nickname", req.Nickname),
				zap.String("final_nickname", nickname),
				zap.Int("nickname_length", len(nickname)))
			
			// Prepare metadata with default values
			metadata := map[string]interface{}{
				"created_via": "coinbase_cdp",
				"email": req.Email,
			}
			// Merge any additional metadata from request
			if req.Metadata != nil {
				for k, v := range req.Metadata {
					metadata[k] = v
				}
			}
			
			// Convert metadata to JSON bytes
			metadataBytes, err := json.Marshal(metadata)
			if err != nil {
				return fmt.Errorf("failed to marshal metadata: %w", err)
			}
			
			// Create main wallet entry
			wallet, err := qtx.CreateWallet(ctx, db.CreateWalletParams{
				WorkspaceID:   workspaceID,
				WalletType:    string(db.WalletTypeCoinbaseWallet),
				WalletAddress: req.WalletAddress, // Same address for all EVM networks
				NetworkType:   network.NetworkType,
				NetworkID: pgtype.UUID{
					Bytes: network.ID,
					Valid: true,
				},
				Nickname: pgtype.Text{
					String: nickname,
					Valid:  true,
				},
				IsPrimary: pgtype.Bool{Bool: false, Valid: true},
				Verified:  pgtype.Bool{Bool: true, Valid: true}, // CDP wallets are pre-verified
				Metadata:  metadataBytes,
			})
			if err != nil {
				return fmt.Errorf("failed to create wallet for network %s: %w", network.Name, err)
			}
			
			logger.Log.Info("Wallet created",
				zap.String("wallet_id", wallet.ID.String()),
				zap.Bool("nickname_valid", wallet.Nickname.Valid),
				zap.String("nickname_value", wallet.Nickname.String),
				zap.Bool("metadata_not_nil", wallet.Metadata != nil),
				zap.Int("metadata_length", len(wallet.Metadata)))

			// Create Coinbase wallet entry
			_, err = qtx.CreateCoinbaseWallet(ctx, db.CreateCoinbaseWalletParams{
				WalletID:       wallet.ID,
				CoinbaseUserID: coinbaseUser.ID,
				CdpWalletID:    pgtype.Text{Valid: false}, // CDP doesn't provide separate wallet IDs
				ChainID:        network.ChainID,
				State:          "active",
			})
			if err != nil {
				return fmt.Errorf("failed to create Coinbase wallet entry for network %s: %w", network.Name, err)
			}

			createdWallets = append(createdWallets, wallet)
		}

		return nil
	})

	if err != nil {
		return nil, fmt.Errorf("failed to create Coinbase wallets: %w", err)
	}

	logger.Log.Info("Successfully created Coinbase wallets",
		zap.String("workspace_id", workspaceID.String()),
		zap.String("user_id", coinbaseUser.ID.String()),
		zap.Int("wallet_count", len(createdWallets)))

	return &responses.CreateCoinbaseWalletResponse{
		UserID:      coinbaseUser.ID.String(),
		Email:       req.Email,
		WalletCount: len(createdWallets),
		Wallets:     createdWallets,
		Message:     "Coinbase wallets created successfully for all active networks",
	}, nil
}

// ListWallets lists all Coinbase wallets for a workspace
func (s *CoinbaseService) ListWallets(ctx context.Context, workspaceID uuid.UUID) (*responses.ListCoinbaseWalletsResponse, error) {
	// Get Coinbase user for this workspace
	coinbaseUser, err := s.db.GetCoinbaseUserByWorkspaceID(ctx, workspaceID)
	if err != nil {
		if errors.Is(err, pgx.ErrNoRows) {
			return nil, fmt.Errorf("no Coinbase wallets found for this workspace")
		}
		return nil, fmt.Errorf("failed to fetch Coinbase user: %w", err)
	}

	// Get all wallets for this Coinbase user
	wallets, err := s.db.ListCoinbaseWalletsByUserID(ctx, coinbaseUser.ID)
	if err != nil {
		return nil, fmt.Errorf("failed to fetch Coinbase wallets: %w", err)
	}

	// Convert database results to response format
	walletResponses := make([]responses.CoinbaseWalletResponse, 0, len(wallets))
	for _, w := range wallets {
		walletResp := responses.CoinbaseWalletResponse{
			ID:             w.ID,
			WalletID:       w.WalletID,
			CoinbaseUserID: w.CoinbaseUserID,
			ChainID:        w.ChainID,
			State:          w.State,
			WalletAddress:  w.WalletAddress,
			CreatedAt:      w.CreatedAt.Time,
			UpdatedAt:      w.UpdatedAt.Time,
		}

		// Add optional fields
		if w.Nickname.Valid {
			walletResp.NetworkName = w.Nickname.String
		}
		if w.NetworkID.Valid {
			networkID := uuid.UUID(w.NetworkID.Bytes)
			walletResp.NetworkID = &networkID
		}

		walletResponses = append(walletResponses, walletResp)
	}

	return &responses.ListCoinbaseWalletsResponse{
		UserID:  coinbaseUser.ID.String(),
		Email:   coinbaseUser.Email,
		Wallets: walletResponses,
	}, nil
}

// GetWallet retrieves a specific Coinbase wallet
func (s *CoinbaseService) GetWallet(ctx context.Context, workspaceID uuid.UUID, walletID uuid.UUID) (*responses.GetCoinbaseWalletResponse, error) {
	// Get the wallet
	wallet, err := s.db.GetWalletByID(ctx, db.GetWalletByIDParams{
		ID:          walletID,
		WorkspaceID: workspaceID,
	})
	if err != nil {
		if errors.Is(err, pgx.ErrNoRows) {
			return nil, fmt.Errorf("wallet not found")
		}
		return nil, fmt.Errorf("failed to fetch wallet: %w", err)
	}

	// Verify it's a Coinbase wallet
	if wallet.WalletType != string(db.WalletTypeCoinbaseWallet) {
		return nil, fmt.Errorf("wallet is not a Coinbase wallet")
	}

	// Get Coinbase wallet details
	coinbaseWallet, err := s.db.GetCoinbaseWalletByWalletID(ctx, walletID)
	if err != nil {
		return nil, fmt.Errorf("failed to fetch Coinbase wallet details: %w", err)
	}

	return &responses.GetCoinbaseWalletResponse{
		Wallet:         wallet,
		CoinbaseWallet: coinbaseWallet,
	}, nil
}

// DeleteWallet soft deletes a Coinbase wallet
func (s *CoinbaseService) DeleteWallet(ctx context.Context, walletID uuid.UUID) error {
	// Execute within transaction
	err := helpers.WithTransaction(ctx, s.dbPool, func(tx pgx.Tx) error {
		qtx := s.db.WithTx(tx)

		// Get Coinbase wallet details first
		coinbaseWallet, err := qtx.GetCoinbaseWalletByWalletID(ctx, walletID)
		if err != nil {
			if errors.Is(err, pgx.ErrNoRows) {
				return fmt.Errorf("Coinbase wallet not found")
			}
			return fmt.Errorf("failed to fetch Coinbase wallet: %w", err)
		}

		// Delete Coinbase wallet entry
		err = qtx.DeleteCoinbaseWallet(ctx, coinbaseWallet.ID)
		if err != nil {
			return fmt.Errorf("failed to delete Coinbase wallet: %w", err)
		}

		// Delete main wallet entry
		err = qtx.SoftDeleteWallet(ctx, walletID)
		if err != nil {
			return fmt.Errorf("failed to delete wallet: %w", err)
		}

		return nil
	})

	return err
}
