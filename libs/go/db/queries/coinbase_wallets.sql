-- name: CreateCoinbaseWallet :one
INSERT INTO coinbase_wallets (
    wallet_id,
    coinbase_user_id,
    cdp_wallet_id,
    chain_id,
    state
) VALUES (
    $1, $2, $3, $4, $5
) RETURNING *;

-- name: GetCoinbaseWallet :one
SELECT * FROM coinbase_wallets
WHERE id = $1 AND deleted_at IS NULL
LIMIT 1;

-- name: GetCoinbaseWalletByWalletID :one
SELECT * FROM coinbase_wallets
WHERE wallet_id = $1 AND deleted_at IS NULL
LIMIT 1;

-- name: ListCoinbaseWalletsByUserID :many
SELECT cw.*, w.wallet_address, w.network_id, w.nickname
FROM coinbase_wallets cw
JOIN wallets w ON cw.wallet_id = w.id
WHERE cw.coinbase_user_id = $1 
  AND cw.deleted_at IS NULL
  AND w.deleted_at IS NULL
ORDER BY cw.created_at DESC;

-- name: UpdateCoinbaseWalletState :one
UPDATE coinbase_wallets
SET 
    state = $2,
    updated_at = CURRENT_TIMESTAMP
WHERE id = $1
RETURNING *;

-- name: DeleteCoinbaseWallet :exec
UPDATE coinbase_wallets
SET 
    deleted_at = CURRENT_TIMESTAMP,
    updated_at = CURRENT_TIMESTAMP
WHERE id = $1;