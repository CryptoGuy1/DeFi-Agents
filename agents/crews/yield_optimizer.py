"""
Yield Optimizer Agent
=====================
Agent that finds and allocates to the highest yield opportunities across DeFi protocols.
"""

from datetime import datetime
from typing import Dict, Any, List, Tuple, Optional
from dataclasses import dataclass

from loguru import logger

from crews.base_agent import (
    BaseAgent, MarketContext, AgentDecision, DecisionType, AgentStatus
)
from config.settings import settings, agent_type_config


@dataclass
class YieldOpportunity:
    """Represents a yield opportunity."""
    protocol: str
    asset: str
    pool_address: str
    apy: float
    tvl: float
    risk_score: int
    type: str  # "lending", "liquidity", "staking"
    rewards: List[str]  # Reward tokens
    lockup_days: int
    

class YieldOptimizerAgent(BaseAgent):
    """
    Agent that continuously scans for the best yield opportunities
    and recommends allocation changes.
    """
    
    def __init__(self, agent_id: str):
        config = agent_type_config.YIELD_OPTIMIZER
        super().__init__(
            agent_id=agent_id,
            agent_type="yield_optimizer",
            description=config["description"],
            risk_tolerance=config["risk_tolerance"],
        )
        self.min_yield_threshold = config["min_yield_threshold"]
        self.supported_protocols = config["protocols"]
        self.current_allocations: Dict[str, float] = {}
        self.known_opportunities: List[YieldOpportunity] = []
    
    def _build_analysis_prompt(self, context: MarketContext) -> str:
        """Build yield optimization analysis prompt."""
        
        # Get protocol-specific yield data
        yield_data = context.protocol_data.get("yields", {})
        current_positions = context.protocol_data.get("positions", {})
        
        # Format yield opportunities
        opportunities_text = self._format_opportunities(yield_data)
        positions_text = self._format_positions(current_positions)
        memory_context = self.memory.get_context_summary()
        
        return f"""
## Current Market Context
- Timestamp: {context.timestamp.isoformat()}
- ETH Price: ${context.eth_price_usd:,.2f}
- Gas Price: {context.gas_price_gwei:.1f} gwei
- Market Sentiment: {context.market_sentiment}
- Volatility Index: {context.volatility_index:.2f}

## Available Yield Opportunities
{opportunities_text}

## Current Portfolio Positions
{positions_text}

## Recent Decisions
{memory_context}

## Your Task
Analyze the yield opportunities and current positions to determine if any reallocation would improve returns while maintaining acceptable risk.

Consider:
1. Current APY vs opportunity cost
2. Gas costs for reallocation (current gas: {context.gas_price_gwei} gwei)
3. Smart contract risk of each protocol
4. Impermanent loss risk for liquidity positions
5. Token reward sustainability
6. Lock-up periods and liquidity needs

Minimum yield threshold: {self.min_yield_threshold * 100}% APY

Respond with your analysis and decision in JSON format.
"""
    
    def _format_opportunities(self, yield_data: Dict) -> str:
        """Format yield opportunities for prompt."""
        if not yield_data:
            return "No yield data available."
        
        lines = []
        for protocol, pools in yield_data.items():
            lines.append(f"\n### {protocol.upper()}")
            if isinstance(pools, list):
                for pool in pools:
                    lines.append(
                        f"- {pool.get('name', 'Unknown')}: "
                        f"APY {pool.get('apy', 0):.2f}%, "
                        f"TVL ${pool.get('tvl', 0):,.0f}, "
                        f"Risk: {pool.get('risk', 'medium')}"
                    )
            elif isinstance(pools, dict):
                for name, data in pools.items():
                    apy = data.get('apy', 0) if isinstance(data, dict) else data
                    lines.append(f"- {name}: APY {apy:.2f}%")
        
        return "\n".join(lines) if lines else "No opportunities found."
    
    def _format_positions(self, positions: Dict) -> str:
        """Format current positions for prompt."""
        if not positions:
            return "No current positions."
        
        lines = []
        total_value = 0
        
        for protocol, position in positions.items():
            if isinstance(position, dict):
                value = position.get('value_usd', 0)
                apy = position.get('current_apy', 0)
                total_value += value
                lines.append(
                    f"- {protocol}: ${value:,.2f} at {apy:.2f}% APY"
                )
        
        lines.insert(0, f"Total Value: ${total_value:,.2f}\n")
        return "\n".join(lines)
    
    async def execute(self, decision: AgentDecision) -> Tuple[bool, str]:
        """Execute a yield optimization decision."""
        if decision.decision_type != DecisionType.EXECUTE:
            return True, "No action required"
        
        self.status = AgentStatus.EXECUTING
        
        try:
            # Log the execution
            logger.info(
                f"Yield Optimizer executing: {decision.action} "
                f"on {decision.target_protocol} for ${decision.amount:,.2f}"
            )
            
            # In production, this would:
            # 1. Withdraw from current position if needed
            # 2. Approve tokens for new protocol
            # 3. Deposit into new yield opportunity
            # 4. Update tracking
            
            # For now, simulate success
            self.last_execution = datetime.utcnow()
            self.status = AgentStatus.IDLE
            
            return True, f"Successfully executed yield optimization: {decision.action}"
            
        except Exception as e:
            logger.error(f"Yield optimization execution failed: {e}")
            self.status = AgentStatus.ERROR
            return False, str(e)
    
    async def scan_opportunities(self) -> List[YieldOpportunity]:
        """Scan all supported protocols for yield opportunities."""
        opportunities = []
        
        # This would integrate with actual protocol APIs/contracts
        # Simulated data for structure
        
        return opportunities
    
    def calculate_optimal_allocation(
        self,
        opportunities: List[YieldOpportunity],
        total_capital: float,
        risk_budget: float
    ) -> Dict[str, float]:
        """
        Calculate optimal allocation across opportunities.
        Uses a simple risk-adjusted return optimization.
        """
        allocations = {}
        
        # Filter by minimum yield and risk
        valid_opps = [
            o for o in opportunities 
            if o.apy >= self.min_yield_threshold * 100 
            and o.risk_score <= 70
        ]
        
        if not valid_opps:
            return {}
        
        # Sort by risk-adjusted return (APY / risk_score)
        valid_opps.sort(
            key=lambda x: x.apy / max(x.risk_score, 1),
            reverse=True
        )
        
        # Allocate with protocol limits
        remaining_capital = total_capital
        max_per_protocol = total_capital * settings.MAX_PROTOCOL_EXPOSURE
        
        for opp in valid_opps:
            if remaining_capital <= 0:
                break
            
            # Cap at protocol exposure limit
            allocation = min(remaining_capital, max_per_protocol)
            
            key = f"{opp.protocol}_{opp.asset}"
            allocations[key] = allocation
            remaining_capital -= allocation
        
        return allocations
