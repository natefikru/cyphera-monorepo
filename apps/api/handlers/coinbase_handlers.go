package handlers

import (
	"net/http"

	"github.com/cyphera/cyphera-api/libs/go/client/coinbase"
	"github.com/cyphera/cyphera-api/libs/go/db"
	"github.com/cyphera/cyphera-api/libs/go/services"
	"github.com/cyphera/cyphera-api/libs/go/types/api/requests"
	"github.com/gin-gonic/gin"
	"github.com/google/uuid"
)

// CoinbaseHandler handles API requests related to Coinbase CDP wallet management
type CoinbaseHandler struct {
	common          *CommonServices
	coinbaseClient  *coinbase.CoinbaseClient
	coinbaseService *services.CoinbaseService
}

// NewCoinbaseHandler creates a new instance of CoinbaseHandler
func NewCoinbaseHandler(common *CommonServices, coinbaseClient *coinbase.CoinbaseClient) *CoinbaseHandler {
	// Get database pool for service initialization
	pool, _ := common.GetDBPool()
	// Type assert the Querier interface to *Queries
	queries, _ := common.db.(*db.Queries)
	coinbaseService := services.NewCoinbaseService(queries, pool)
	
	return &CoinbaseHandler{
		common:          common,
		coinbaseClient:  coinbaseClient,
		coinbaseService: coinbaseService,
	}
}

// CreateWallet godoc
// @Summary Create Coinbase CDP wallets for all active networks
// @Description Creates Coinbase CDP wallets for a workspace across all active CDP-supported networks
// @Tags coinbase
// @Accept json
// @Produce json
// @Param workspace_id path string true "Workspace ID"
// @Param request body CreateCoinbaseWalletRequest true "Create wallet request"
// @Success 200 {object} map[string]interface{}
// @Failure 400 {object} map[string]interface{}
// @Failure 500 {object} map[string]interface{}
// @Router /api/v1/admin/coinbase/wallets/{workspace_id} [post]
func (h *CoinbaseHandler) CreateWallet(c *gin.Context) {
	// Validate workspace ID from path parameter
	workspaceIDStr := c.Param("workspace_id")
	workspaceID, err := uuid.Parse(workspaceIDStr)
	if err != nil {
		sendError(c, http.StatusBadRequest, "Invalid workspace ID format", err)
		return
	}

	// Validate that the workspace exists
	_, err = h.common.db.GetWorkspace(c.Request.Context(), workspaceID)
	if err != nil {
		handleDBError(c, err, "Workspace not found")
		return
	}

	var req requests.CreateCoinbaseWalletRequest
	if err := c.ShouldBindJSON(&req); err != nil {
		sendError(c, http.StatusBadRequest, "Invalid request body", err)
		return
	}

	// Use service to create wallets
	response, err := h.coinbaseService.CreateWallets(c.Request.Context(), workspaceID, req)
	if err != nil {
		if err.Error() == "Coinbase wallet already exists for this workspace" {
			sendError(c, http.StatusConflict, err.Error(), nil)
		} else if err.Error() == "no active CDP-supported networks configured" {
			sendError(c, http.StatusBadRequest, err.Error(), nil)
		} else {
			sendError(c, http.StatusInternalServerError, "Failed to create Coinbase wallets", err)
		}
		return
	}

	sendSuccess(c, http.StatusOK, response)
}

// ListWallets godoc
// @Summary List Coinbase wallets for a workspace
// @Description Lists all Coinbase CDP wallets associated with a workspace
// @Tags coinbase
// @Accept json
// @Produce json
// @Param workspace_id path string true "Workspace ID"
// @Success 200 {object} map[string]interface{}
// @Failure 400 {object} map[string]interface{}
// @Failure 404 {object} map[string]interface{}
// @Router /api/v1/admin/coinbase/wallets/{workspace_id} [get]
func (h *CoinbaseHandler) ListWallets(c *gin.Context) {
	// Validate workspace ID from path parameter
	workspaceIDStr := c.Param("workspace_id")
	workspaceID, err := uuid.Parse(workspaceIDStr)
	if err != nil {
		sendError(c, http.StatusBadRequest, "Invalid workspace ID format", err)
		return
	}

	// Use service to list wallets
	response, err := h.coinbaseService.ListWallets(c.Request.Context(), workspaceID)
	if err != nil {
		if err.Error() == "no Coinbase wallets found for this workspace" {
			sendError(c, http.StatusNotFound, err.Error(), nil)
		} else {
			sendError(c, http.StatusInternalServerError, "Failed to fetch Coinbase wallets", err)
		}
		return
	}

	sendSuccess(c, http.StatusOK, response)
}

// GetWallet godoc
// @Summary Get a specific Coinbase wallet
// @Description Gets details of a specific Coinbase CDP wallet
// @Tags coinbase
// @Accept json
// @Produce json
// @Param workspace_id path string true "Workspace ID"
// @Param wallet_id path string true "Wallet ID"
// @Success 200 {object} map[string]interface{}
// @Failure 400 {object} map[string]interface{}
// @Failure 404 {object} map[string]interface{}
// @Router /api/v1/admin/coinbase/wallets/{workspace_id}/{wallet_id} [get]
func (h *CoinbaseHandler) GetWallet(c *gin.Context) {
	// Validate workspace ID from path parameter
	workspaceIDStr := c.Param("workspace_id")
	workspaceID, err := uuid.Parse(workspaceIDStr)
	if err != nil {
		sendError(c, http.StatusBadRequest, "Invalid workspace ID format", err)
		return
	}
	
	// Validate wallet ID from path parameter
	walletIDStr := c.Param("wallet_id")
	walletID, err := uuid.Parse(walletIDStr)
	if err != nil {
		sendError(c, http.StatusBadRequest, "Invalid wallet ID format", err)
		return
	}

	// Use service to get wallet
	response, err := h.coinbaseService.GetWallet(c.Request.Context(), workspaceID, walletID)
	if err != nil {
		if err.Error() == "wallet not found" || err.Error() == "wallet is not a Coinbase wallet" {
			sendError(c, http.StatusNotFound, err.Error(), nil)
		} else {
			sendError(c, http.StatusInternalServerError, "Failed to fetch wallet", err)
		}
		return
	}

	sendSuccess(c, http.StatusOK, response)
}

// DeleteWallet godoc
// @Summary Delete a Coinbase wallet
// @Description Soft deletes a Coinbase CDP wallet
// @Tags coinbase
// @Accept json
// @Produce json
// @Param wallet_id path string true "Wallet ID"
// @Success 200 {object} map[string]interface{}
// @Failure 400 {object} map[string]interface{}
// @Failure 404 {object} map[string]interface{}
// @Router /api/v1/admin/coinbase/wallets/{wallet_id} [delete]
func (h *CoinbaseHandler) DeleteWallet(c *gin.Context) {
	// Validate wallet ID from path parameter
	walletIDStr := c.Param("wallet_id")
	walletID, err := uuid.Parse(walletIDStr)
	if err != nil {
		sendError(c, http.StatusBadRequest, "Invalid wallet ID format", err)
		return
	}

	// Use service to delete wallet
	err = h.coinbaseService.DeleteWallet(c.Request.Context(), walletID)
	if err != nil {
		if err.Error() == "Coinbase wallet not found" {
			sendError(c, http.StatusNotFound, err.Error(), nil)
		} else {
			sendError(c, http.StatusInternalServerError, "Failed to delete wallet", err)
		}
		return
	}

	sendSuccess(c, http.StatusOK, map[string]interface{}{
		"message": "Wallet deleted successfully",
	})
}