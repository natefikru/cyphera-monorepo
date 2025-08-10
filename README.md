# Cyphera Platform

> ⚠️ **NOTICE:** This repository is temporarily public for the Coinbase Hackathon submission on August 10th, 2025. This is a private project and will return to private status after the hackathon review period.

[![Build Status](https://github.com/your-org/cyphera-api/workflows/CI/badge.svg)](https://github.com/your-org/cyphera-api/actions)
[![Go Report Card](https://goreportcard.com/badge/github.com/your-org/cyphera-api)](https://goreportcard.com/report/github.com/your-org/cyphera-api)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Cyphera is a next-generation Web3 subscription platform that leverages **Web3Auth Smart Accounts** and **MetaMask's Delegation Toolkit** to enable seamless crypto-native recurring payments. Built as a modern monorepo, Cyphera provides gasless transactions and automated subscription billing with social login capabilities.

## 💡 Why Cyphera?

### The Problem
Traditional crypto payments require manual wallet interactions for every transaction, making subscriptions impractical. Users face complex wallet setups, high gas fees, and constant transaction approvals - creating friction that prevents mainstream adoption.

### Our Solution
Cyphera eliminates these barriers by combining best-in-class Web3 infrastructure:
- **Web3Auth Smart Accounts** enable users to create wallets with their Google or social accounts in seconds
- **Account Abstraction (ERC-4337)** provides gasless onboarding and transaction sponsorship
- **MetaMask Delegation Toolkit** automates recurring payments without user interaction
- **MoonPay Offramp** lets merchants instantly convert crypto revenue to fiat
- **Multi-chain Support** across Base and Ethereum (BSC and Linea coming soon)

### The Result
- **For Users:** One-click social login, no gas fees, set-and-forget subscriptions
- **For Merchants:** Automated billing, instant fiat conversion, global customer reach
- **For Developers:** Production-ready infrastructure with simple APIs

## ⚡ Quick Start

Get started in under 10 minutes:

```bash
# Clone and install
git clone https://github.com/your-org/cyphera-api.git
cd cyphera-api
npm run install:all

# Setup environment
cp .env.example .env
# Edit .env with your configuration

# Start all services
npm run dev:all
```

**🌐 Access Points:**
- **Web App:** http://localhost:3000
- **API Server:** http://localhost:8000  
- **Health Check:** http://localhost:8000/health

**📖 For detailed setup instructions:** [Quick Start Guide →](docs/quick-start.md)

## 🎯 Key Features

- **🔐 Web3Auth Smart Accounts** - Social login with Google, Twitter, Discord creating ERC-4337 wallets
- **⚡ MetaMask Delegation Toolkit** - Automated subscription processing without manual approvals
- **🚀 Account Abstraction** - Gasless transactions with sponsored gas fees
- **🔄 Automated Recurring Billing** - Background processor handles subscription renewals automatically
- **💸 MoonPay Offramp** - Convert crypto earnings to fiat with instant bank transfers
- **🌐 Multi-Chain Support** - Base and Ethereum in production (BSC and Linea coming soon)
- **🔗 Future-Ready Integrations** - Prepared for Circle and Coinbase wallet SDKs

## 🏗️ Architecture

Cyphera's monorepo architecture consists of four core services working in harmony:

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Web Frontend  │    │     Main API    │    │  Delegation     │
│   (Next.js 15)  │ ── │   (Go/Gin)      │ ── │  Server         │
│   Port: 3000    │    │   Port: 8000    │    │  (Node.js/gRPC) │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │              ┌────────▼────────┐              │
         │              │  Subscription   │              │
         │              │   Processor     │              │
         │              │  (Go/Cron Job)  │              │
         │              └────────┬────────┘              │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │     PostgreSQL          │
                    │     Database            │
                    └─────────────────────────┘
```

### Core Services

| Service | Technology | Purpose | Port |
|---------|------------|---------|------|
| **[Web App](apps/web-app/)** | Next.js 15 + TypeScript | Customer & merchant dashboard with Web3Auth integration | 3000 |
| **[Main API](apps/api/)** | Go + Gin | REST API handling auth, subscriptions, and wallet operations | 8000 |
| **[Delegation Server](apps/delegation-server/)** | Node.js + gRPC | MetaMask delegation & smart account operations | 50051 |
| **[Subscription Processor](apps/subscription-processor/)** | Go + Cron | Automated billing engine for recurring crypto payments | - |

**📖 For detailed architecture information:** [Architecture Guide →](docs/architecture.md)

## 🔄 Subscription Processor

The subscription processor is a critical component that enables truly automated crypto subscriptions:

### How It Works
1. **Scheduled Execution** - Runs every hour to check for due subscriptions
2. **Smart Delegation** - Uses stored MetaMask delegations to process payments
3. **Automatic Retry** - Handles failed transactions with exponential backoff
4. **Multi-Chain Support** - Processes subscriptions across all supported networks
5. **Event Logging** - Comprehensive audit trail for all payment attempts

### Key Features
- **Zero User Interaction** - Payments process automatically without wallet popups
- **Gas Optimization** - Batches transactions when possible to reduce costs
- **Failure Handling** - Automatic retries with merchant notifications
- **Flexible Billing** - Supports daily, weekly, monthly, and annual cycles
- **Real-Time Updates** - Webhook notifications for successful/failed payments

### Running the Processor
```bash
# Development mode with hot reload
npm run dev:subscription

# Production build
make build-subprocessor

# Deploy to AWS Lambda
make deploy-subscription-processor
```

## 🚀 Development Commands

### Essential Commands
```bash
# Development servers
npm run dev:all              # Run all services including subscription processor
npm run dev:web              # Web app only  
npm run dev:api              # API server only
npm run dev:delegation       # Delegation server only
npm run dev:subscription     # Subscription processor only

# Installation & Setup
npm run install:all          # Install all dependencies
npm run generate:all         # Generate code (SQLC, gRPC)
npm run setup               # Full setup (install + generate)

# Testing & Quality
npm run test:all            # Run all tests
npm run lint                # Lint code
npm run format              # Format code
npm run typecheck           # TypeScript checking

# Building
npm run build:all           # Build all services
npm run build:web           # Build web app
npm run clean               # Clean build artifacts
```

### Database Operations
```bash
docker-compose up postgres  # Start PostgreSQL
npm run db:migrate          # Apply migrations  
npm run db:reset           # Reset database
make gen                   # Regenerate SQLC code
```

## 📚 Documentation

### Getting Started
- **[Quick Start](docs/quick-start.md)** - 10-minute setup guide
- **[Architecture Overview](docs/architecture.md)** - System design and components
- **[API Reference](docs/api-reference.md)** - Complete API documentation

### Service Documentation  
- **[Web Application](apps/web-app/README.md)** - Frontend development guide
- **[Main API Server](apps/api/README.md)** - Backend API development  
- **[Delegation Server](apps/delegation-server/README.md)** - Blockchain operations
- **[Subscription Processor](apps/subscription-processor/README.md)** - Background jobs

### Operations
- **[Deployment Guide](docs/deployment.md)** - Production deployment
- **[Troubleshooting](docs/troubleshooting.md)** - Common issues and solutions
- **[Contributing Guide](docs/contributing.md)** - Development workflow

## 🛠️ Technology Stack

### Web3 & Wallet Infrastructure
- **🔐 Web3Auth Smart Accounts** - Social login with ERC-4337 account abstraction
- **⚡ MetaMask Delegation Toolkit** - Automated transaction signing for subscriptions
- **🔗 Viem & Wagmi** - Type-safe Ethereum interactions
- **🌐 Multi-Chain Support** - Base and Ethereum (BSC and Linea coming soon)
- **💳 Account Abstraction** - ERC-4337 implementation for gasless transactions
- **🚀 Smart Contract Wallets** - Non-custodial wallets with programmable permissions

### Backend Services
- **Languages:** Go 1.21+, Node.js 18+
- **Frameworks:** Gin (REST), gRPC, Express
- **Database:** PostgreSQL 15+ with SQLC for type-safe queries
- **Background Jobs:** Cron-based subscription processor
- **Deployment:** AWS Lambda, ECS, Docker

### Frontend
- **Framework:** Next.js 15 with App Router
- **Language:** TypeScript with strict mode
- **Styling:** Tailwind CSS + shadcn/ui components
- **State Management:** Zustand
- **Authentication:** Web3Auth + JWT tokens
- **Wallet Connection:** RainbowKit + Wagmi

### Infrastructure
- **Cloud:** AWS (Lambda, ECS, RDS, Secrets Manager)
- **CI/CD:** GitHub Actions with automated testing
- **Monitoring:** CloudWatch, Structured Logging with correlation IDs
- **Development:** Docker Compose, Hot Reload, Air for Go

## 🌟 Core Web3 Technologies

### Web3Auth Smart Accounts
- **Social Login** - Google, Twitter, Discord, Email authentication
- **ERC-4337 Account Abstraction** - Smart contract wallets with programmable logic
- **Non-Custodial Architecture** - Users maintain control of their keys
- **MPC Technology** - Distributed key generation for enhanced security
- **Seamless Onboarding** - Web2 UX with Web3 capabilities

### MetaMask Delegation Toolkit
- **Automated Subscriptions** - No manual approval for recurring payments
- **Gasless Transactions** - Merchants sponsor gas fees for users
- **Smart Account Integration** - Full ERC-4337 compatibility
- **Caveat Enforcers** - Granular permission controls with on-chain enforcement:
  - **Spending Limits** - Cap maximum transaction amounts per period
  - **Time Restrictions** - Set expiry dates and time windows for delegations
  - **Target Contracts** - Restrict interactions to specific smart contracts
  - **Rate Limiting** - Control transaction frequency to prevent abuse
  - **Custom Logic** - Implement business-specific rules on-chain
- **Multi-Chain Support** - Works across all supported networks

### MoonPay (Offramp Integration)
- **Instant Fiat Conversion** - Convert crypto revenue to USD/EUR/GBP
- **Bank Transfer Support** - Direct deposits to merchant bank accounts
- **Compliance Built-in** - KYC/AML checks handled automatically
- **Global Coverage** - Support for 150+ countries and 30+ currencies
- **Competitive Rates** - Enterprise pricing for high-volume merchants

## 🚀 Future Integrations

### Circle (Coming Soon)
- **Programmable Wallets** - Ready to integrate when smart account support is available
- **Developer-Friendly APIs** - Prepared for Circle's wallet infrastructure

### Coinbase (Coming Soon)
- **Smart Wallet SDK** - Ready to adopt when ERC-4337 support is released
- **Base Network Optimization** - Prepared for enhanced Coinbase L2 integration

## 🔐 Security Features

- **Multi-Factor Authentication** - Web3Auth + traditional 2FA
- **JWT Token Management** - Stateless, secure session handling
- **Role-Based Access Control** - Granular merchant/customer permissions  
- **Secure Key Storage** - AWS Secrets Manager for sensitive data
- **API Key Authentication** - Service-to-service security with rate limiting
- **End-to-End Encryption** - Data protection at rest and in transit
- **Audit Logging** - Complete transaction and access history

## 🌐 Supported Networks

| Network | Mainnet | Testnet | Status |
|---------|---------|---------|--------|
| Base | ✅ | Base Sepolia | Production |
| Ethereum | ✅ | Sepolia | Production |
| BSC | 🚧 | BSC Testnet | Coming Soon |
| Linea | 🚧 | Linea Sepolia | Coming Soon |

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guide](docs/contributing.md) for details.

### Development Workflow
1. **Fork & Clone:** Get the code locally
2. **Setup:** Run `npm run setup` for full installation
3. **Develop:** Make changes with hot reload
4. **Test:** Run `npm run test:all` before committing
5. **Submit:** Create a pull request

### Code Standards
- **Go:** Follow standard Go conventions, use `gofmt`
- **TypeScript:** ESLint + Prettier configuration
- **Commits:** Conventional commit messages
- **Documentation:** Update docs for new features

## 📊 Project Status

- **Version:** 2.0.0 (Monorepo Architecture)
- **Status:** Production Ready
- **License:** MIT
- **Next.js:** 15.0.0 (App Router)
- **Node.js:** ≥18.0.0 required
- **Go:** ≥1.21 required
- **PostgreSQL:** ≥15.0 required

### Recent Milestones
- ✅ **Monorepo Migration** - Unified codebase with shared libraries
- ✅ **Web3Auth Smart Accounts** - Social login with ERC-4337 wallets
- ✅ **Account Abstraction** - Full ERC-4337 implementation for gasless transactions
- ✅ **MetaMask Delegation** - Automated subscription processing
- ✅ **Subscription Processor** - Background job system for recurring payments
- ✅ **Invoice Management** - Automated invoice generation and delivery for subscriptions
- ✅ **Smart Dunning System** - Intelligent retry logic for failed payments with customer notifications
- ✅ **Multi-Chain Support** - Base and Ethereum in production (BSC and Linea coming soon)
- ✅ **MoonPay Integration** - Fiat offramp for merchant payouts

### Upcoming Features
- 🚧 **EIP-7702 Support** - Native account abstraction for EOAs (Externally Owned Accounts)
- 🚧 **Coinbase Offramps** - Direct fiat conversion through Coinbase infrastructure
- 🚧 **Webhook System** - Real-time payment notifications
- 🚧 **Analytics Dashboard** - Subscription metrics and insights

## 🆘 Support

- **[Troubleshooting Guide](docs/troubleshooting.md)** - Common issues
- **[GitHub Issues](https://github.com/your-org/cyphera-api/issues)** - Bug reports
- **[Discussions](https://github.com/your-org/cyphera-api/discussions)** - Questions
- **Documentation** - Comprehensive guides in `/docs`

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🤝 Partnership Opportunities

Cyphera is actively seeking partnerships with leading Web3 infrastructure providers. We're particularly interested in:
- Enhanced wallet infrastructure integrations
- Layer 2 scaling solutions
- Cross-chain payment protocols
- Decentralized identity providers

**Contact:** admin@cypherapay.com

---

**Built by the Cyphera Team** | [Website](https://cyphera.io) | [Documentation](docs/) | [GitHub](https://github.com/cyphera)

*Empowering the next generation of Web3 commerce with seamless subscription infrastructure.*