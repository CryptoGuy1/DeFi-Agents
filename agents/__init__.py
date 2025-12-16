"""
DeFi Agents Framework
=====================

A multi-agent system for autonomous DeFi strategy execution
with human-in-the-loop oversight and explainable AI.

Modules:
- crews: AI agents for different DeFi strategies
- adapters: Protocol-specific integrations
- memory: Long-term agent memory with vector DB
- backtesting: Historical simulation framework
- config: Configuration management
- tools: Shared utilities and DeFi tools

Usage:
    from agents.crews import AgentOrchestrator
    from agents.config import settings
    
    # Initialize and run agents
    orchestrator = AgentOrchestrator()
    orchestrator.initialize_agents()
    await orchestrator.start()
"""

__version__ = "0.1.0"
__author__ = "DeFi Agents Team"

from .config.settings import settings, AgentSettings

__all__ = [
    "settings",
    "AgentSettings",
    "__version__",
]
