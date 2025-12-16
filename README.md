# Multi-Agent DeFi Strategy Execution Framework

A production-ready framework for AI agents that autonomously execute DeFi strategies with human oversight, explainable AI, and comprehensive risk management.

![Architecture](docs/architecture.png)

## 🌟 Features

### AI-Powered Strategy Execution
- **Yield Optimizer**: Finds and allocates to highest yield opportunities across lending protocols
- **Arbitrage Hunter**: Detects and executes price discrepancies across DEXes
- **Liquidation Protector**: Monitors and protects lending positions from liquidation
- **Portfolio Rebalancer**: Maintains target allocation across protocols
- **Gas Optimizer**: Optimizes transaction timing based on gas prices
- **Risk Manager**: Master agent that oversees all decisions and enforces limits

### Explainable AI (XAI)
- Every decision includes detailed reasoning from the LLM
- Reasoning hashes stored on-chain for audit trail
- Full decision context preserved for analysis
- Confidence scores and risk assessments for each action

### Human-in-the-Loop
- Configurable approval thresholds
- High-value actions queued for manual review
- Emergency stop functionality
- Real-time notifications

### Risk Management
- Portfolio-level VaR (Value at Risk) calculation
- Position concentration limits
- Protocol exposure limits
- Correlation monitoring
- Automatic agent suspension on risk threshold breach

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      Frontend Dashboard                          │
│  (React + TypeScript + Tailwind + Recharts)                     │
└─────────────────────────────┬───────────────────────────────────┘
                              │ WebSocket / REST
┌─────────────────────────────▼───────────────────────────────────┐
│                      Backend API                                 │
│  (FastAPI + SQLAlchemy + Celery)                                │
└─────────────────────────────┬───────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────┐
│                   Agent Orchestrator                             │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐            │
│  │    Yield     │ │  Arbitrage   │ │     Risk     │            │
│  │  Optimizer   │ │   Hunter     │ │   Manager    │            │
│  └──────────────┘ └──────────────┘ └──────────────┘            │
│  (CrewAI + LangChain + OpenAI/Ollama)                          │
└─────────────────────────────┬───────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────┐
│                   Smart Contracts                                │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐            │
│  │   Strategy   │ │    Agent     │ │   Protocol   │            │
│  │    Vault     │ │   Registry   │ │   Adapters   │            │
│  └──────────────┘ └──────────────┘ └──────────────┘            │
│  (Solidity + Hardhat + OpenZeppelin)                            │
└─────────────────────────────────────────────────────────────────┘
```

## 📋 Prerequisites

- Node.js >= 18
- Python >= 3.11
- Docker & Docker Compose
- OpenAI API Key (or Ollama for local LLM)
- Ethereum RPC URL (Alchemy/Infura)

## 🚀 Quick Start

### 1. Clone and Setup

```bash
git clone https://github.com/your-repo/defi-agents-framework.git
cd defi-agents-framework
cp .env.example .env
# Edit .env with your API keys
```

### 2. Start with Docker Compose

```bash
# Start all services (database, redis, backend, frontend)
docker-compose up -d

# Start with local Hardhat node
docker-compose --profile dev up -d

# Start with mainnet fork
docker-compose --profile fork up -d

# Include monitoring (Prometheus + Grafana)
docker-compose --profile monitoring up -d
```

### 3. Deploy Contracts

```bash
cd contracts
npm install
npx hardhat compile
npx hardhat run scripts/deploy.js --network localhost
```

### 4. Run Migrations

```bash
cd backend
alembic upgrade head
```

### 5. Access Dashboard

Open http://localhost:3000 in your browser.

## 🔧 Configuration

### Environment Variables

```env
# LLM Configuration
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4-turbo-preview

# Or use local Ollama
USE_LOCAL_LLM=true
OLLAMA_MODEL=llama2

# Blockchain
RPC_URL=https://eth-mainnet.g.alchemy.com/v2/...
PRIVATE_KEY=0x...
CHAIN_ID=1

# Contract Addresses (after deployment)
VAULT_ADDRESS=0x...
REGISTRY_ADDRESS=0x...

# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/defi_agents

# Risk Parameters
MAX_POSITION_SIZE_USD=100000
MAX_SINGLE_TRADE_PERCENT=10
MAX_PROTOCOL_EXPOSURE_PERCENT=25
HUMAN_APPROVAL_THRESHOLD_USD=50000
```

### Risk Parameters

Edit `agents/config/settings.py`:

```python
class RiskConfig:
    MAX_POSITION_SIZE_USD = 100_000
    MAX_SINGLE_TRADE_PERCENT = 10
    MAX_PROTOCOL_EXPOSURE_PERCENT = 25
    MAX_DRAWDOWN_PERCENT = 15
    MIN_HEALTH_FACTOR = 1.5
    HIGH_RISK_SCORE_THRESHOLD = 70
```

## 📊 API Endpoints

### Orchestrator
- `GET /api/orchestrator/status` - Current status
- `POST /api/orchestrator/start` - Start agents
- `POST /api/orchestrator/stop` - Stop agents
- `POST /api/orchestrator/pause` - Pause execution

### Agents
- `GET /api/agents` - List all agents
- `GET /api/agents/{id}` - Get agent details
- `POST /api/agents/{id}/pause` - Pause agent
- `GET /api/agents/{id}/decisions` - Get agent decisions

### Approvals
- `GET /api/approvals` - Pending approvals
- `POST /api/approvals/{id}/approve` - Approve decision
- `POST /api/approvals/{id}/reject` - Reject decision

### Risk
- `GET /api/risk/metrics` - Portfolio risk metrics
- `GET /api/risk/positions` - Current positions
- `POST /api/risk/emergency-stop` - Emergency shutdown

### Analytics
- `GET /api/analytics/performance` - Historical performance
- `GET /api/analytics/agent/{id}` - Agent-specific analytics

## 🧪 Testing

### Smart Contracts
```bash
cd contracts
npx hardhat test
npx hardhat coverage
```

### Backend
```bash
cd backend
pytest tests/ -v
```

### Integration Tests
```bash
pytest tests/integration/ -v
```

## 📈 Decision Flow

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Market    │───▶│    Agent    │───▶│    Risk     │
│   Context   │    │   Analyze   │    │   Review    │
└─────────────┘    └─────────────┘    └──────┬──────┘
                                              │
                          ┌───────────────────┴───────────────────┐
                          │                                       │
                          ▼                                       ▼
                   ┌─────────────┐                         ┌─────────────┐
                   │   Approve   │                         │    Veto     │
                   │  (< $50k)   │                         │  (High Risk)│
                   └──────┬──────┘                         └─────────────┘
                          │
            ┌─────────────┴─────────────┐
            │                           │
            ▼                           ▼
     ┌─────────────┐             ┌─────────────┐
     │   Execute   │             │    Queue    │
     │   Direct    │             │  Approval   │
     └─────────────┘             └─────────────┘
```

## 🔒 Security Considerations

1. **Private Keys**: Never commit private keys. Use environment variables or a secrets manager.

2. **Smart Contract Audits**: Have contracts audited before mainnet deployment.

3. **Risk Limits**: Start with conservative limits and increase gradually.

4. **Monitoring**: Set up alerts for unusual activity.

5. **Emergency Stop**: Test the emergency stop functionality regularly.

## 🗺 Roadmap

- [x] Core agent framework
- [x] Yield Optimizer agent
- [x] Arbitrage Hunter agent
- [x] Risk Manager agent
- [x] Smart contracts (Vault, Registry)
- [x] Backend API
- [x] Frontend dashboard
- [ ] Protocol adapters (Aave, Compound, Uniswap)
- [ ] Backtesting framework
- [ ] Multi-chain support
- [ ] Advanced analytics
- [ ] Telegram/Discord notifications
- [ ] Governance token integration

## 📄 License

MIT License - see [LICENSE](LICENSE)

## 🤝 Contributing

Contributions welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) first.

## ⚠️ Disclaimer

This software is for educational purposes only. DeFi involves significant financial risk. Use at your own risk and never invest more than you can afford to lose.

---

Built with ❤️ for the DeFi ecosystem
