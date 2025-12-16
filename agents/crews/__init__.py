"""
AI Agent Crews
==============
Multi-agent system for autonomous DeFi strategy execution.
"""

from .base_agent import (
    BaseAgent,
    AgentStatus,
    DecisionType,
    MarketContext,
    AgentDecision,
    AgentMemory,
)
from .yield_optimizer import YieldOptimizerAgent
from .arbitrage_hunter import ArbitrageHunterAgent
from .liquidation_protector import LiquidationProtectorAgent
from .rebalancer import RebalancerAgent
from .gas_optimizer import GasOptimizerAgent
from .risk_manager import RiskManagerAgent, RiskLevel, PortfolioRisk
from .orchestrator import AgentOrchestrator, OrchestratorStatus

__all__ = [
    # Base
    "BaseAgent",
    "AgentStatus",
    "DecisionType",
    "MarketContext",
    "AgentDecision",
    "AgentMemory",
    # Agents
    "YieldOptimizerAgent",
    "ArbitrageHunterAgent",
    "LiquidationProtectorAgent",
    "RebalancerAgent",
    "GasOptimizerAgent",
    "RiskManagerAgent",
    "RiskLevel",
    "PortfolioRisk",
    # Orchestration
    "AgentOrchestrator",
    "OrchestratorStatus",
]
