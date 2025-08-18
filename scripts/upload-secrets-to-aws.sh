#!/bin/bash
set -eo pipefail

# Script to upload secrets from .env file to AWS Secrets Manager and Parameter Store
# Usage: ./scripts/upload-secrets-to-aws.sh [dev|prod]

STAGE="${1:-dev}"
AWS_REGION="${AWS_REGION:-us-east-1}"

echo "=== Uploading Secrets to AWS for stage: ${STAGE} ==="
echo "Region: ${AWS_REGION}"
echo ""

# Load .env file if it exists
if [ -f ".env" ]; then
    echo "Loading .env file..."
    export $(cat .env | grep -v '^#' | xargs)
else
    echo "ERROR: .env file not found. Please create it with your secrets."
    exit 1
fi

# Function to create or update a secret in Secrets Manager
create_or_update_secret() {
    local secret_name="$1"
    local secret_value="$2"
    local description="$3"
    
    if [ -z "$secret_value" ]; then
        echo "  ⚠️  Skipping $secret_name (no value provided)"
        return
    fi
    
    # Check if secret exists
    if aws secretsmanager describe-secret --secret-id "$secret_name" --region "$AWS_REGION" >/dev/null 2>&1; then
        echo "  📝 Updating existing secret: $secret_name"
        aws secretsmanager update-secret \
            --secret-id "$secret_name" \
            --secret-string "$secret_value" \
            --region "$AWS_REGION" >/dev/null
    else
        echo "  ✨ Creating new secret: $secret_name"
        aws secretsmanager create-secret \
            --name "$secret_name" \
            --description "$description" \
            --secret-string "$secret_value" \
            --region "$AWS_REGION" >/dev/null
    fi
}

# Function to create or update SSM parameter
create_or_update_parameter() {
    local param_name="$1"
    local param_value="$2"
    local param_type="${3:-String}"
    local description="$4"
    
    if [ -z "$param_value" ]; then
        echo "  ⚠️  Skipping $param_name (no value provided)"
        return
    fi
    
    # Check if parameter exists
    if aws ssm get-parameter --name "$param_name" --region "$AWS_REGION" >/dev/null 2>&1; then
        echo "  📝 Updating existing parameter: $param_name"
        aws ssm put-parameter \
            --name "$param_name" \
            --value "$param_value" \
            --type "$param_type" \
            --overwrite \
            --region "$AWS_REGION" >/dev/null
    else
        echo "  ✨ Creating new parameter: $param_name"
        aws ssm put-parameter \
            --name "$param_name" \
            --value "$param_value" \
            --type "$param_type" \
            --description "$description" \
            --region "$AWS_REGION" >/dev/null
    fi
}

echo "1. Creating/Updating Secrets in Secrets Manager..."
echo "================================================="

# Web3Auth Secrets
create_or_update_secret \
    "/cyphera/cyphera-api/web3auth-client-id-${STAGE}" \
    "$WEB3AUTH_CLIENT_ID" \
    "Web3Auth Client ID for Cyphera API - ${STAGE}"

create_or_update_secret \
    "/cyphera/cyphera-api/web3auth-jwks-endpoint-${STAGE}" \
    "$WEB3AUTH_JWKS_ENDPOINT" \
    "Web3Auth JWKS Endpoint for Cyphera API - ${STAGE}"

create_or_update_secret \
    "/cyphera/cyphera-api/web3auth-issuer-${STAGE}" \
    "$WEB3AUTH_ISSUER" \
    "Web3Auth Issuer for Cyphera API - ${STAGE}"

create_or_update_secret \
    "/cyphera/cyphera-api/web3auth-audience-${STAGE}" \
    "$WEB3AUTH_AUDIENCE" \
    "Web3Auth Audience for Cyphera API - ${STAGE}"

# Email Service
create_or_update_secret \
    "/cyphera/cyphera-api/resend-api-key-${STAGE}" \
    "$RESEND_API_KEY" \
    "Resend API Key for Cyphera API - ${STAGE}"

# Coinbase CDP
create_or_update_secret \
    "/cyphera/cyphera-api/cdp-project-id-${STAGE}" \
    "$CDP_PROJECT_ID" \
    "Coinbase CDP Project ID for Cyphera API - ${STAGE}"

# Payment Sync Encryption Key
if [ -n "$PAYMENT_SYNC_ENCRYPTION_KEY" ]; then
    create_or_update_secret \
        "/cyphera/cyphera-api/payment-sync-encryption-key-${STAGE}" \
        "$PAYMENT_SYNC_ENCRYPTION_KEY" \
        "Payment Sync Encryption Key for Cyphera API - ${STAGE}"
fi

# Circle API Key (if not already exists)
if [ -n "$CIRCLE_API_KEY" ]; then
    create_or_update_secret \
        "/cyphera/cyphera-api/circle-api-key-${STAGE}" \
        "$CIRCLE_API_KEY" \
        "Circle API Key for Cyphera API - ${STAGE}"
fi

# CoinMarketCap API Key (if not already exists)
if [ -n "$COIN_MARKET_CAP_API_KEY" ]; then
    create_or_update_secret \
        "/cyphera/cyphera-api/coin-market-cap-api-key-${STAGE}" \
        "$COIN_MARKET_CAP_API_KEY" \
        "CoinMarketCap API Key for Cyphera API - ${STAGE}"
fi

# Infura API Key (for delegation server)
if [ -n "$INFURA_API_KEY" ]; then
    create_or_update_secret \
        "/cyphera/delegation-server/infura-api-key-${STAGE}" \
        "$INFURA_API_KEY" \
        "Infura API Key for Delegation Server - ${STAGE}"
fi

echo ""
echo "2. Creating/Updating SSM Parameter Store ARN References..."
echo "==========================================================="

# Function to get secret ARN
get_secret_arn() {
    local secret_name="$1"
    aws secretsmanager describe-secret --secret-id "$secret_name" --region "$AWS_REGION" --query 'ARN' --output text 2>/dev/null || echo ""
}

# Store ARNs in SSM Parameter Store
for secret_name in \
    "web3auth-client-id" \
    "web3auth-jwks-endpoint" \
    "web3auth-issuer" \
    "web3auth-audience" \
    "resend-api-key" \
    "cdp-project-id" \
    "payment-sync-encryption-key" \
    "circle-api-key" \
    "coin-market-cap-api-key"
do
    full_secret_name="/cyphera/cyphera-api/${secret_name}-${STAGE}"
    secret_arn=$(get_secret_arn "$full_secret_name")
    
    if [ -n "$secret_arn" ]; then
        param_name="/cyphera/cyphera-api/${secret_name}-arn-${STAGE}"
        create_or_update_parameter \
            "$param_name" \
            "$secret_arn" \
            "String" \
            "ARN of ${secret_name} secret - ${STAGE}"
    fi
done

# Infura ARN (delegation server)
infura_secret_name="/cyphera/delegation-server/infura-api-key-${STAGE}"
infura_arn=$(get_secret_arn "$infura_secret_name")
if [ -n "$infura_arn" ]; then
    create_or_update_parameter \
        "/cyphera/delegation-server/infura-api-key-arn-${STAGE}" \
        "$infura_arn" \
        "String" \
        "ARN of Infura API Key secret - ${STAGE}"
fi

echo ""
echo "3. Creating/Updating Optional Configuration Parameters..."
echo "=========================================================="

# Note: EMAIL_FROM_ADDRESS, EMAIL_FROM_NAME, and BASE_URL are not in .env
# They use default values in the code, so we're not uploading them

# Smart Wallet Address (SecureString)
if [ -n "$CYPHERA_SMART_WALLET_ADDRESS" ]; then
    create_or_update_parameter \
        "/cyphera/wallet/smart-wallet-address-${STAGE}" \
        "$CYPHERA_SMART_WALLET_ADDRESS" \
        "SecureString" \
        "Cyphera Smart Wallet Address - ${STAGE}"
fi

echo ""
echo "✅ Secret upload complete!"
echo ""
echo "Next steps:"
echo "1. Run Terraform to create any missing infrastructure:"
echo "   cd infrastructure/terraform"
echo "   terraform init"
echo "   terraform plan -var='stage=${STAGE}'"
echo "   terraform apply -var='stage=${STAGE}'"
echo ""
echo "2. Deploy the Lambda function:"
echo "   sam build --template infrastructure/aws-sam/template-cyphera-api.yaml"
echo "   ./scripts/deploy_cyphera_api.sh"
echo ""
echo "Or use GitHub Actions to deploy automatically on push to dev/main branch."