# DeFi Agents Framework - Makefile
# ================================

.PHONY: help install dev test lint format clean docker-up docker-down deploy

# Default target
help:
	@echo "DeFi Agents Framework - Available Commands"
	@echo "==========================================="
	@echo ""
	@echo "Development:"
	@echo "  make install     - Install all dependencies"
	@echo "  make dev         - Start development environment"
	@echo "  make test        - Run all tests"
	@echo "  make lint        - Run linters"
	@echo "  make format      - Format code"
	@echo ""
	@echo "Docker:"
	@echo "  make docker-up   - Start all services with Docker"
	@echo "  make docker-down - Stop all Docker services"
	@echo "  make docker-logs - View Docker logs"
	@echo ""
	@echo "Blockchain:"
	@echo "  make node        - Start local Hardhat node"
	@echo "  make deploy-local- Deploy contracts to local node"
	@echo "  make deploy-test - Deploy to testnet (Sepolia)"
	@echo "  make compile     - Compile smart contracts"
	@echo ""
	@echo "Agents:"
	@echo "  make agents      - Run agent orchestrator"
	@echo "  make backtest    - Run backtest (use ARGS for options)"
	@echo ""
	@echo "Cleaning:"
	@echo "  make clean       - Clean build artifacts"
	@echo "  make clean-all   - Clean everything including node_modules"

# ====================
# Installation
# ====================

install: install-contracts install-agents install-backend install-frontend
	@echo "✅ All dependencies installed"

install-contracts:
	@echo "📦 Installing contract dependencies..."
	cd contracts && npm install

install-agents:
	@echo "📦 Installing agent dependencies..."
	cd agents && pip install -r requirements.txt

install-backend:
	@echo "📦 Installing backend dependencies..."
	cd backend && pip install -r requirements.txt

install-frontend:
	@echo "📦 Installing frontend dependencies..."
	cd frontend && npm install

# ====================
# Development
# ====================

dev:
	@echo "🚀 Starting development environment..."
	@make -j4 dev-node dev-backend dev-frontend dev-watch

dev-node:
	cd contracts && npx hardhat node

dev-backend:
	cd backend && uvicorn api.main:app --reload --port 8000

dev-frontend:
	cd frontend && npm run dev

dev-watch:
	@echo "Watching for changes..."

# ====================
# Testing
# ====================

test: test-contracts test-agents test-backend
	@echo "✅ All tests passed"

test-contracts:
	@echo "🧪 Testing contracts..."
	cd contracts && npx hardhat test

test-agents:
	@echo "🧪 Testing agents..."
	cd agents && pytest tests/ -v

test-backend:
	@echo "🧪 Testing backend..."
	cd backend && pytest tests/ -v

test-integration:
	@echo "🧪 Running integration tests..."
	pytest tests/integration/ -v

coverage:
	@echo "📊 Generating coverage report..."
	cd contracts && npx hardhat coverage
	cd agents && pytest --cov=. --cov-report=html

# ====================
# Linting & Formatting
# ====================

lint: lint-contracts lint-python lint-frontend
	@echo "✅ Linting complete"

lint-contracts:
	@echo "🔍 Linting contracts..."
	cd contracts && npx solhint 'src/**/*.sol'

lint-python:
	@echo "🔍 Linting Python..."
	cd agents && ruff check .
	cd backend && ruff check .

lint-frontend:
	@echo "🔍 Linting frontend..."
	cd frontend && npm run lint

format:
	@echo "✨ Formatting code..."
	cd agents && ruff format .
	cd backend && ruff format .
	cd frontend && npm run format

# ====================
# Docker
# ====================

docker-up:
	@echo "🐳 Starting Docker services..."
	docker-compose up -d

docker-down:
	@echo "🐳 Stopping Docker services..."
	docker-compose down

docker-logs:
	docker-compose logs -f

docker-build:
	@echo "🐳 Building Docker images..."
	docker-compose build

docker-clean:
	docker-compose down -v --rmi local

# ====================
# Blockchain
# ====================

node:
	@echo "⛓️ Starting local Hardhat node..."
	cd contracts && npx hardhat node

node-fork:
	@echo "⛓️ Starting Hardhat node with mainnet fork..."
	cd contracts && npx hardhat node --fork $(MAINNET_RPC_URL)

compile:
	@echo "⛓️ Compiling contracts..."
	cd contracts && npx hardhat compile

deploy-local:
	@echo "⛓️ Deploying to local node..."
	cd contracts && npx hardhat run scripts/deploy.js --network localhost

deploy-test:
	@echo "⛓️ Deploying to Sepolia testnet..."
	cd contracts && npx hardhat run scripts/deploy.js --network sepolia

verify:
	@echo "⛓️ Verifying contracts on Etherscan..."
	cd contracts && npx hardhat verify --network $(NETWORK) $(CONTRACT_ADDRESS)

# ====================
# Agents
# ====================

agents:
	@echo "🤖 Starting agent orchestrator..."
	cd agents && python -m agents run

backtest:
	@echo "📊 Running backtest..."
	cd agents && python -m agents backtest $(ARGS)

agent-test:
	@echo "🤖 Testing single agent..."
	cd agents && python -m agents test --type $(TYPE)

status:
	@echo "📊 Checking system status..."
	cd agents && python -m agents status

# ====================
# Database
# ====================

db-migrate:
	@echo "🗄️ Running database migrations..."
	cd backend && alembic upgrade head

db-rollback:
	@echo "🗄️ Rolling back last migration..."
	cd backend && alembic downgrade -1

db-reset:
	@echo "🗄️ Resetting database..."
	cd backend && alembic downgrade base && alembic upgrade head

# ====================
# Cleaning
# ====================

clean:
	@echo "🧹 Cleaning build artifacts..."
	rm -rf contracts/cache contracts/artifacts
	rm -rf agents/__pycache__ agents/**/__pycache__
	rm -rf backend/__pycache__ backend/**/__pycache__
	rm -rf .pytest_cache .coverage htmlcov
	rm -rf frontend/dist

clean-all: clean
	@echo "🧹 Cleaning all dependencies..."
	rm -rf contracts/node_modules
	rm -rf frontend/node_modules
	rm -rf agents/venv

# ====================
# Production
# ====================

build:
	@echo "🏗️ Building for production..."
	cd frontend && npm run build
	cd contracts && npx hardhat compile

deploy-prod:
	@echo "🚀 Deploying to production..."
	@echo "⚠️  Make sure you have configured production environment!"
	cd contracts && npx hardhat run scripts/deploy.js --network mainnet
