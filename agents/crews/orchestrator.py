"""
Agent Orchestrator
==================
Coordinates all DeFi agents, manages execution flow, and handles decision routing.
"""

import asyncio
from datetime import datetime
from typing import Dict, List, Any, Optional, Type
from dataclasses import dataclass, field
from enum import Enum

from loguru import logger

from crews.base_agent import (
    BaseAgent, MarketContext, AgentDecision, DecisionType, AgentStatus
)
from crews.yield_optimizer import YieldOptimizerAgent
from crews.arbitrage_hunter import ArbitrageHunterAgent
from crews.risk_manager import RiskManagerAgent
from config.settings import settings


class OrchestratorStatus(str, Enum):
    """Orchestrator operational status."""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    ERROR = "error"


@dataclass
class ExecutionResult:
    """Result of an agent execution."""
    agent_id: str
    decision: AgentDecision
    risk_approved: bool
    executed: bool
    result: str
    timestamp: datetime


@dataclass
class OrchestratorState:
    """Current state of the orchestrator."""
    status: OrchestratorStatus
    cycle_count: int
    last_cycle: Optional[datetime]
    agents_active: int
    pending_approvals: int
    recent_executions: List[ExecutionResult] = field(default_factory=list)


class AgentOrchestrator:
    """
    Master orchestrator that coordinates all DeFi agents.
    
    Responsibilities:
    - Initialize and manage agent lifecycle
    - Coordinate execution cycles
    - Route decisions through risk manager
    - Handle human approval queue
    - Maintain system state
    """
    
    def __init__(self):
        self.status = OrchestratorStatus.IDLE
        self.agents: Dict[str, BaseAgent] = {}
        self.risk_manager: Optional[RiskManagerAgent] = None
        self.cycle_count = 0
        self.last_cycle: Optional[datetime] = None
        
        # Queues
        self.pending_approvals: List[AgentDecision] = []
        self.execution_history: List[ExecutionResult] = []
        
        # Configuration
        self.execution_interval = settings.EXECUTION_INTERVAL_SECONDS
        self.max_concurrent_executions = 3
        
        logger.info("Agent Orchestrator initialized")
    
    def initialize_agents(self):
        """Initialize all agent types."""
        # Create Risk Manager first (supervises others)
        self.risk_manager = RiskManagerAgent("risk_manager_001")
        self.agents["risk_manager_001"] = self.risk_manager
        
        # Create strategy agents
        yield_optimizer = YieldOptimizerAgent("yield_optimizer_001")
        self.agents["yield_optimizer_001"] = yield_optimizer
        self.risk_manager.register_agent(yield_optimizer)
        
        arbitrage_hunter = ArbitrageHunterAgent("arbitrage_hunter_001")
        self.agents["arbitrage_hunter_001"] = arbitrage_hunter
        self.risk_manager.register_agent(arbitrage_hunter)
        
        # Would also create:
        # - LiquidationProtectorAgent
        # - RebalancerAgent
        # - GasOptimizerAgent
        
        logger.info(f"Initialized {len(self.agents)} agents")
    
    async def start(self):
        """Start the orchestrator main loop."""
        self.status = OrchestratorStatus.RUNNING
        logger.info("Starting Agent Orchestrator...")
        
        try:
            while self.status == OrchestratorStatus.RUNNING:
                await self._run_cycle()
                await asyncio.sleep(self.execution_interval)
        except Exception as e:
            logger.error(f"Orchestrator error: {e}")
            self.status = OrchestratorStatus.ERROR
    
    async def _run_cycle(self):
        """Run one orchestration cycle."""
        self.cycle_count += 1
        cycle_start = datetime.utcnow()
        
        logger.info(f"=== Cycle {self.cycle_count} started ===")
        
        try:
            # 1. Gather market context
            context = await self._gather_market_context()
            
            # 2. Run all agents in parallel
            decisions = await self._collect_agent_decisions(context)
            
            # 3. Route through risk manager
            approved_decisions = await self._risk_review(decisions)
            
            # 4. Execute approved decisions
            results = await self._execute_decisions(approved_decisions)
            
            # 5. Update state
            self.last_cycle = cycle_start
            self.execution_history.extend(results)
            
            # Keep history bounded
            if len(self.execution_history) > 1000:
                self.execution_history = self.execution_history[-500:]
            
            logger.info(
                f"=== Cycle {self.cycle_count} completed: "
                f"{len(results)} executions ==="
            )
            
        except Exception as e:
            logger.error(f"Cycle {self.cycle_count} failed: {e}")
    
    async def _gather_market_context(self) -> MarketContext:
        """Gather current market data for all agents."""
        # In production, this would fetch from:
        # - Price oracles (Chainlink)
        # - DEX prices (Uniswap, etc.)
        # - Protocol APYs (Aave, Compound)
        # - Gas prices
        # - On-chain analytics
        
        # Simulated context for structure
        return MarketContext(
            timestamp=datetime.utcnow(),
            eth_price_usd=2500.0,  # Would fetch from oracle
            gas_price_gwei=30.0,   # Would fetch from node
            total_tvl_usd=50_000_000_000,  # Would aggregate from DeFiLlama
            market_sentiment="neutral",
            volatility_index=0.5,
            protocol_data={
                "yields": {
                    "aave": [
                        {"name": "USDC Supply", "apy": 4.5, "tvl": 5_000_000_000, "risk": "low"},
                        {"name": "ETH Supply", "apy": 2.1, "tvl": 3_000_000_000, "risk": "low"},
                    ],
                    "compound": [
                        {"name": "USDC", "apy": 4.2, "tvl": 2_000_000_000, "risk": "low"},
                    ],
                },
                "prices": {
                    "ETH/USDC": {
                        "uniswap": 2500.50,
                        "curve": 2499.80,
                        "balancer": 2500.10,
                    },
                },
                "positions": {},
                "portfolio": {
                    "total_value": 100000,
                    "positions": {
                        "aave_usdc": 50000,
                        "compound_usdc": 30000,
                        "cash": 20000,
                    },
                },
                "risk_metrics": {
                    "var_95": 0.03,
                    "var_99": 0.05,
                    "drawdown": 0.01,
                    "concentration": 0.4,
                    "correlation": 0.6,
                    "liquidation_risk": 0.01,
                    "risk_score": 35,
                },
            },
        )
    
    async def _collect_agent_decisions(
        self, 
        context: MarketContext
    ) -> List[AgentDecision]:
        """Collect decisions from all agents."""
        decisions = []
        
        # Run agents concurrently (except risk manager)
        tasks = []
        for agent_id, agent in self.agents.items():
            if agent_id != self.risk_manager.agent_id:
                tasks.append(self._run_agent(agent, context))
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for result in results:
            if isinstance(result, AgentDecision):
                decisions.append(result)
            elif isinstance(result, Exception):
                logger.error(f"Agent error: {result}")
        
        return decisions
    
    async def _run_agent(
        self, 
        agent: BaseAgent, 
        context: MarketContext
    ) -> AgentDecision:
        """Run a single agent's analysis."""
        try:
            return await agent.analyze(context)
        except Exception as e:
            logger.error(f"Agent {agent.agent_id} failed: {e}")
            raise
    
    async def _risk_review(
        self, 
        decisions: List[AgentDecision]
    ) -> List[AgentDecision]:
        """Route all decisions through risk manager."""
        if not self.risk_manager:
            logger.warning("No risk manager - executing without review")
            return decisions
        
        approved = []
        
        for decision in decisions:
            # Skip HOLD decisions
            if decision.decision_type == DecisionType.HOLD:
                continue
            
            # Get risk assessment
            assessment = await self.risk_manager.review_decision(decision)
            
            if assessment.approved:
                approved.append(decision)
            else:
                logger.warning(
                    f"Decision vetoed by risk manager: {assessment.veto_reason}"
                )
            
            # Queue high-value for human approval
            if decision.requires_approval:
                self.pending_approvals.append(decision)
                logger.info(f"Decision queued for human approval: {decision.action}")
        
        return approved
    
    async def _execute_decisions(
        self, 
        decisions: List[AgentDecision]
    ) -> List[ExecutionResult]:
        """Execute approved decisions."""
        results = []
        
        # Limit concurrent executions
        semaphore = asyncio.Semaphore(self.max_concurrent_executions)
        
        async def execute_with_semaphore(decision: AgentDecision):
            async with semaphore:
                agent = self.agents.get(decision.agent_id)
                if not agent:
                    return ExecutionResult(
                        agent_id=decision.agent_id,
                        decision=decision,
                        risk_approved=True,
                        executed=False,
                        result="Agent not found",
                        timestamp=datetime.utcnow(),
                    )
                
                success, result = await agent.execute(decision)
                
                return ExecutionResult(
                    agent_id=decision.agent_id,
                    decision=decision,
                    risk_approved=True,
                    executed=success,
                    result=result,
                    timestamp=datetime.utcnow(),
                )
        
        tasks = [execute_with_semaphore(d) for d in decisions]
        results = await asyncio.gather(*tasks)
        
        return list(results)
    
    async def approve_pending(self, decision_index: int) -> bool:
        """Approve a pending decision (human-in-the-loop)."""
        if decision_index >= len(self.pending_approvals):
            return False
        
        decision = self.pending_approvals.pop(decision_index)
        agent = self.agents.get(decision.agent_id)
        
        if agent:
            success, result = await agent.execute(decision)
            logger.info(f"Approved decision executed: {result}")
            return success
        
        return False
    
    async def reject_pending(self, decision_index: int) -> bool:
        """Reject a pending decision."""
        if decision_index >= len(self.pending_approvals):
            return False
        
        decision = self.pending_approvals.pop(decision_index)
        logger.info(f"Decision rejected: {decision.action}")
        return True
    
    def pause(self):
        """Pause the orchestrator."""
        self.status = OrchestratorStatus.PAUSED
        for agent in self.agents.values():
            agent.pause()
        logger.info("Orchestrator paused")
    
    def resume(self):
        """Resume the orchestrator."""
        self.status = OrchestratorStatus.RUNNING
        for agent in self.agents.values():
            agent.resume()
        logger.info("Orchestrator resumed")
    
    def stop(self):
        """Stop the orchestrator."""
        self.status = OrchestratorStatus.IDLE
        logger.info("Orchestrator stopped")
    
    def get_state(self) -> OrchestratorState:
        """Get current orchestrator state."""
        active_count = sum(
            1 for a in self.agents.values() 
            if a.status not in [AgentStatus.PAUSED, AgentStatus.ERROR]
        )
        
        return OrchestratorState(
            status=self.status,
            cycle_count=self.cycle_count,
            last_cycle=self.last_cycle,
            agents_active=active_count,
            pending_approvals=len(self.pending_approvals),
            recent_executions=self.execution_history[-10:],
        )
    
    def get_agent_status(self) -> Dict[str, Dict]:
        """Get status of all agents."""
        return {
            agent_id: agent.get_status()
            for agent_id, agent in self.agents.items()
        }
    
    def get_pending_approvals(self) -> List[Dict]:
        """Get list of pending approvals."""
        return [
            {
                "index": i,
                "agent_id": d.agent_id,
                "action": d.action,
                "amount": d.amount,
                "reasoning": d.reasoning,
                "confidence": d.confidence,
                "risk_score": d.risk_score,
            }
            for i, d in enumerate(self.pending_approvals)
        ]


# Create global orchestrator instance
orchestrator = AgentOrchestrator()
