-- name: CreateCoinbaseUser :one
INSERT INTO coinbase_users (
    workspace_id,
    email,
    cdp_user_id,
    status
) VALUES (
    $1, $2, $3, $4
) RETURNING *;

-- name: GetCoinbaseUser :one
SELECT * FROM coinbase_users
WHERE id = $1 AND deleted_at IS NULL
LIMIT 1;

-- name: GetCoinbaseUserByWorkspaceID :one
SELECT * FROM coinbase_users
WHERE workspace_id = $1
LIMIT 1;

-- name: UpdateCoinbaseUser :one
UPDATE coinbase_users
SET 
    email = COALESCE(sqlc.narg('email'), email),
    cdp_user_id = COALESCE(sqlc.narg('cdp_user_id'), cdp_user_id),
    status = COALESCE(sqlc.narg('status'), status),
    updated_at = CURRENT_TIMESTAMP
WHERE id = $1
RETURNING *;

-- name: ListCoinbaseUsers :many
SELECT * FROM coinbase_users
WHERE status = 'ENABLED'
ORDER BY created_at DESC;

-- name: DeleteCoinbaseUser :exec
UPDATE coinbase_users
SET 
    status = 'DISABLED',
    updated_at = CURRENT_TIMESTAMP
WHERE id = $1;