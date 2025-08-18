# --- Secrets for cyphera-api ---

resource "aws_secretsmanager_secret" "circle_api_key" {
  name        = "/cyphera/cyphera-api/circle-api-key-${var.stage}"
  description = "Circle API Key for Cyphera API - ${var.stage}"
  tags = {
    Environment = var.stage
    Project     = "Cyphera"
    Service     = "cyphera-api"
  }
  
  lifecycle {
    ignore_changes = all
  }
}

# Commented out - secret values are managed outside Terraform
# resource "aws_secretsmanager_secret_version" "circle_api_key_version" {
#   secret_id     = aws_secretsmanager_secret.circle_api_key.id
#   secret_string = var.circle_api_key_value
#
#   lifecycle {
#     ignore_changes = [
#       secret_string,
#     ]
#   }
# }

resource "aws_secretsmanager_secret" "coin_market_cap_api_key" {
  name        = "/cyphera/cyphera-api/coin-market-cap-api-key-${var.stage}"
  description = "CoinMarketCap API Key for Cyphera API - ${var.stage}"
  tags = {
    Environment = var.stage
    Project     = "Cyphera"
    Service     = "cyphera-api"
  }
  
  lifecycle {
    ignore_changes = all
  }
}

# resource "aws_secretsmanager_secret_version" "coin_market_cap_api_key_version" {
#   secret_id     = aws_secretsmanager_secret.coin_market_cap_api_key.id
#   secret_string = var.coin_market_cap_api_key_value
# 
#   lifecycle {
#     ignore_changes = [
#       secret_string,
#     ]
#   }
# }

# --- Secrets for delegation-server ---

resource "aws_secretsmanager_secret" "infura_api_key" {
  name        = "/cyphera/delegation-server/infura-api-key-${var.stage}"
  description = "Infura API Key for Delegation Server - ${var.stage}"
  tags = {
    Environment = var.stage
    Project     = "Cyphera"
    Service     = "delegation-server"
  }
  
  lifecycle {
    ignore_changes = all
  }
}

# resource "aws_secretsmanager_secret_version" "infura_api_key_version" {
#   secret_id     = aws_secretsmanager_secret.infura_api_key.id
#   secret_string = var.infura_api_key_value
# 
#   lifecycle {
#     ignore_changes = [
#       secret_string,
#     ]
#   }
# }

resource "aws_secretsmanager_secret" "pimlico_api_key" {
  name        = "/cyphera/delegation-server/pimlico-api-key-${var.stage}"
  description = "Pimlico API Key for Delegation Server - ${var.stage}"
  tags = {
    Environment = var.stage
    Project     = "Cyphera"
    Service     = "delegation-server"
  }
  
  lifecycle {
    ignore_changes = all
  }
}

# resource "aws_secretsmanager_secret_version" "pimlico_api_key_version" {
#   secret_id     = aws_secretsmanager_secret.pimlico_api_key.id
#   secret_string = var.pimlico_api_key_value
# 
#   lifecycle {
#     ignore_changes = [
#       secret_string,
#     ]
#   }
# }

resource "aws_secretsmanager_secret" "delegation_private_key" {
  name        = "cyphera/delegation-server/private-key-${var.stage}"
  description = "Delegation Server Private Key - ${var.stage} (Managed by Terraform)"
  tags = {
    Environment = var.stage
    Project     = "Cyphera"
    Service     = "delegation-server"
  }
  
  lifecycle {
    ignore_changes = all
  }
}

# resource "aws_secretsmanager_secret_version" "delegation_private_key_version" {
#   secret_id     = aws_secretsmanager_secret.delegation_private_key.id
#   secret_string = var.delegation_private_key_value
# 
#   lifecycle {
#     ignore_changes = [
#       secret_string,
#     ]
#   }
# }

# --- Additional Secrets for cyphera-api ---

# Web3Auth Configuration
resource "aws_secretsmanager_secret" "web3auth_client_id" {
  name        = "/cyphera/cyphera-api/web3auth-client-id-${var.stage}"
  description = "Web3Auth Client ID for Cyphera API - ${var.stage}"
  tags = {
    Environment = var.stage
    Project     = "Cyphera"
    Service     = "cyphera-api"
  }
  
  lifecycle {
    ignore_changes = all
  }
}

# resource "aws_secretsmanager_secret_version" "web3auth_client_id_version" {
#   secret_id     = aws_secretsmanager_secret.web3auth_client_id.id
#   secret_string = var.web3auth_client_id_value
#   lifecycle {
#     ignore_changes = [secret_string]
#   }
# }

resource "aws_secretsmanager_secret" "web3auth_jwks_endpoint" {
  name        = "/cyphera/cyphera-api/web3auth-jwks-endpoint-${var.stage}"
  description = "Web3Auth JWKS Endpoint for Cyphera API - ${var.stage}"
  tags = {
    Environment = var.stage
    Project     = "Cyphera"
    Service     = "cyphera-api"
  }
  
  lifecycle {
    ignore_changes = all
  }
}

# resource "aws_secretsmanager_secret_version" "web3auth_jwks_endpoint_version" {
#   secret_id     = aws_secretsmanager_secret.web3auth_jwks_endpoint.id
#   secret_string = var.web3auth_jwks_endpoint_value
#   lifecycle {
#     ignore_changes = [secret_string]
#   }
# }

resource "aws_secretsmanager_secret" "web3auth_issuer" {
  name        = "/cyphera/cyphera-api/web3auth-issuer-${var.stage}"
  description = "Web3Auth Issuer for Cyphera API - ${var.stage}"
  tags = {
    Environment = var.stage
    Project     = "Cyphera"
    Service     = "cyphera-api"
  }
  
  lifecycle {
    ignore_changes = all
  }
}

# resource "aws_secretsmanager_secret_version" "web3auth_issuer_version" {
#   secret_id     = aws_secretsmanager_secret.web3auth_issuer.id
#   secret_string = var.web3auth_issuer_value
#   lifecycle {
#     ignore_changes = [secret_string]
#   }
# }

resource "aws_secretsmanager_secret" "web3auth_audience" {
  name        = "/cyphera/cyphera-api/web3auth-audience-${var.stage}"
  description = "Web3Auth Audience for Cyphera API - ${var.stage}"
  tags = {
    Environment = var.stage
    Project     = "Cyphera"
    Service     = "cyphera-api"
  }
  
  lifecycle {
    ignore_changes = all
  }
}

# resource "aws_secretsmanager_secret_version" "web3auth_audience_version" {
#   secret_id     = aws_secretsmanager_secret.web3auth_audience.id
#   secret_string = var.web3auth_audience_value
#   lifecycle {
#     ignore_changes = [secret_string]
#   }
# }

# Email Service
resource "aws_secretsmanager_secret" "resend_api_key" {
  name        = "/cyphera/cyphera-api/resend-api-key-${var.stage}"
  description = "Resend API Key for Cyphera API - ${var.stage}"
  tags = {
    Environment = var.stage
    Project     = "Cyphera"
    Service     = "cyphera-api"
  }
  
  lifecycle {
    ignore_changes = all
  }
}

# resource "aws_secretsmanager_secret_version" "resend_api_key_version" {
#   secret_id     = aws_secretsmanager_secret.resend_api_key.id
#   secret_string = var.resend_api_key_value
#   lifecycle {
#     ignore_changes = [secret_string]
#   }
# }

# Coinbase CDP
resource "aws_secretsmanager_secret" "cdp_project_id" {
  name        = "/cyphera/cyphera-api/cdp-project-id-${var.stage}"
  description = "Coinbase CDP Project ID for Cyphera API - ${var.stage}"
  tags = {
    Environment = var.stage
    Project     = "Cyphera"
    Service     = "cyphera-api"
  }
  
  lifecycle {
    ignore_changes = all
  }
}

# resource "aws_secretsmanager_secret_version" "cdp_project_id_version" {
#   secret_id     = aws_secretsmanager_secret.cdp_project_id.id
#   secret_string = var.cdp_project_id_value
#   lifecycle {
#     ignore_changes = [secret_string]
#   }
# }

# RPC API Key (optional)
resource "aws_secretsmanager_secret" "rpc_api_key" {
  name        = "/cyphera/cyphera-api/rpc-api-key-${var.stage}"
  description = "RPC API Key for Cyphera API - ${var.stage}"
  tags = {
    Environment = var.stage
    Project     = "Cyphera"
    Service     = "cyphera-api"
  }
  
  lifecycle {
    ignore_changes = all
  }
}

# resource "aws_secretsmanager_secret_version" "rpc_api_key_version" {
#   secret_id     = aws_secretsmanager_secret.rpc_api_key.id
#   secret_string = var.rpc_api_key_value
#   lifecycle {
#     ignore_changes = [secret_string]
#   }
# } 
