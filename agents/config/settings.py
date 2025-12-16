"""
Agent Configuration
===================
Configuration settings for the multi-agent DeFi framework.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional, List, Dict
from functools import lru_cache


class AgentSettings(BaseSettings):
    """Agent framework configuration."""
    
    # Application
    APP_NAME: str = "DeFi Agent Framework"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    
    # LLM Configuration
    OPENAI_API_KEY: str = Field(..., env="OPENAI_API_KEY")
    OPENAI_MODEL: str = "gpt-4-turbo-preview"
    OPENAI_TEMPERATURE: float = 0.1  # Low for consistent decisions
    MAX_TOKENS: int = 4096
    
    # Alternative LLM (for local deployment)
    USE_LOCAL_LLM: bool = False
    LOCAL_LLM_URL: str = "http://localhost:11434"
    LOCAL_LLM_MODEL: str = "llama2:70b"
    
    # Vector Database (Agent Memory)
    WEAVIATE_URL: str = "http://localhost:8080"
    WEAVIATE_API_KEY: Optional[str] = None
    MEMORY_COLLECTION_NAME: str = "agent_memory"
    
    # Blockchain Configuration
    BLOCKCHAIN_RPC_URL: str = Field("http://localhost:8545", env="RPC_URL")
    CHAIN_ID: int = 1
    PRIVATE_KEY: Optional[str] = Field(None, env="PRIVATE_KEY")
    
    # Contract Addresses (set after deployment)
    VAULT_ADDRESS: Optional[str] = None
    REGISTRY_ADDRESS: Optional[str] = None
    
    # Protocol Addresses (Mainnet)
    UNISWAP_V3_ROUTER: str = "0xE592427A0AEce92De3Edee1F18E0157C05861564"
    UNISWAP_V3_QUOTER: str = "0xb27308f9F90D607463bb33eA1BeBb41C27CE5AB6"
    AAVE_V3_POOL: str = "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2"
    AAVE_V3_ORACLE: str = "0x54586bE62E3c3580375aE3723C145253060Ca0C2"
    COMPOUND_V3_COMET: str = "0xc3d688B66703497DAA19211EEdff47f25384cdc3"
    CURVE_REGISTRY: str = "0x90E00ACe148ca3b23Ac1bC8C240C2a7Dd9c2d7f5"
    BALANCER_VAULT: str = "0xBA12222222228d8Ba445958a75a0704d566BF2C8"
    
    # Token Addresses (Mainnet)
    WETH_ADDRESS: str = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
    USDC_ADDRESS: str = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"
    USDT_ADDRESS: str = "0xdAC17F958D2ee523a2206206994597C13D831ec7"
    DAI_ADDRESS: str = "0x6B175474E89094C44Da98b954EesadFB1dF7c05df"
    WBTC_ADDRESS: str = "0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599"
    
    # Chainlink Oracles
    ETH_USD_ORACLE: str = "0x5f4eC3Df9cbd43714FE2740f5E3616155c5b8419"
    BTC_USD_ORACLE: str = "0xF4030086522a5bEEa4988F8cA5B36dbC97BeE88c"
    
    # Risk Parameters
    MAX_POSITION_SIZE_USD: float = 100000.0
    MAX_SINGLE_TRADE_PERCENT: float = 0.10  # 10% of portfolio
    MAX_PROTOCOL_EXPOSURE: float = 0.25  # 25% per protocol
    MAX_DRAWDOWN_PERCENT: float = 0.15  # 15% max drawdown
    MIN_HEALTH_FACTOR: float = 1.5
    
    # Approval Thresholds
    HUMAN_APPROVAL_THRESHOLD_USD: float = 50000.0
    HIGH_RISK_SCORE_THRESHOLD: int = 70
    
    # Agent Execution
    EXECUTION_INTERVAL_SECONDS: int = 60
    RISK_CHECK_INTERVAL_SECONDS: int = 30
    REBALANCE_THRESHOLD_PERCENT: float = 0.05  # 5% deviation
    
    # Gas Optimization
    MAX_GAS_PRICE_GWEI: float = 100.0
    GAS_PRICE_MULTIPLIER: float = 1.1
    
    # Backtesting
    BACKTEST_START_DATE: str = "2023-01-01"
    BACKTEST_END_DATE: str = "2024-01-01"
    INITIAL_CAPITAL: float = 100000.0
    
    # API/Backend
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://defi_agents:password@localhost:5432/defi_agents"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


class ProtocolConfig:
    """Configuration for DeFi protocol integrations."""
    
    # Uniswap V3 fee tiers
    UNISWAP_FEE_TIERS = [100, 500, 3000, 10000]  # 0.01%, 0.05%, 0.3%, 1%
    
    # Aave V3 modes
    AAVE_INTEREST_RATE_MODE = {
        "STABLE": 1,
        "VARIABLE": 2,
    }
    
    # Compound V3 assets
    COMPOUND_BASE_ASSETS = ["USDC", "ETH"]
    
    # Curve pool types
    CURVE_POOL_TYPES = ["stableswap", "cryptoswap", "tricrypto"]


class AgentTypeConfig:
    """Configuration for different agent types."""
    
    YIELD_OPTIMIZER = {
        "name": "Yield Optimizer",
        "description": "Finds and allocates to highest yield opportunities",
        "risk_tolerance": "medium",
        "rebalance_frequency": "daily",
        "min_yield_threshold": 0.02,  # 2% APY minimum
        "protocols": ["aave", "compound", "curve"],
    }
    
    ARBITRAGE_HUNTER = {
        "name": "Arbitrage Hunter",
        "description": "Detects and executes arbitrage opportunities",
        "risk_tolerance": "low",
        "min_profit_threshold": 0.001,  # 0.1% minimum profit
        "max_slippage": 0.005,  # 0.5% max slippage
        "protocols": ["uniswap", "curve", "balancer"],
    }
    
    LIQUIDATION_PROTECTOR = {
        "name": "Liquidation Protector",
        "description": "Monitors and protects lending positions",
        "risk_tolerance": "very_low",
        "health_factor_target": 2.0,
        "health_factor_warning": 1.5,
        "health_factor_critical": 1.2,
        "protocols": ["aave", "compound"],
    }
    
    REBALANCER = {
        "name": "Portfolio Rebalancer",
        "description": "Maintains target portfolio allocation",
        "risk_tolerance": "medium",
        "rebalance_threshold": 0.05,  # 5% deviation triggers rebalance
        "max_trades_per_rebalance": 5,
    }
    
    GAS_OPTIMIZER = {
        "name": "Gas Optimizer",
        "description": "Optimizes transaction timing for gas costs",
        "risk_tolerance": "low",
        "max_delay_hours": 24,
        "gas_price_percentile": 25,  # Target 25th percentile gas price
    }
    
    RISK_MANAGER = {
        "name": "Risk Manager",
        "description": "Oversees all agents and enforces risk limits",
        "risk_tolerance": "very_low",
        "max_portfolio_var": 0.10,  # 10% Value at Risk
        "correlation_threshold": 0.8,
        "can_veto": True,
    }


@lru_cache()
def get_settings() -> AgentSettings:
    """Get cached settings instance."""
    return AgentSettings()


# Export settings
settings = get_settings()
protocol_config = ProtocolConfig()
agent_type_config = AgentTypeConfig()
