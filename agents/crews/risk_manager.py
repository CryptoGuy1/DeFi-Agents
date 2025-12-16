"""
Risk Manager Agent
==================
Master agent that oversees all other agents and enforces risk limits.
Has veto power over high-risk decisions.
"""

from datetime import datetime, timedelta
from typing import Dict, Any, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

from loguru import logger
import numpy as np

from crews.base_agent import (
    BaseAgent, MarketContext, AgentDecision, DecisionType, AgentStatus
)
from config.settings import settings, agent_type_config


class RiskLevel(str, Enum):
    """Risk level classifications."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class PortfolioRisk:
    """Portfolio risk metrics."""
    total_value_usd: float
    positions: Dict[str, float]  # protocol -> value
    concentration_risk: float  # 0-1, higher = more concentrated
    correlation_risk: float  # Average correlation between positions
    var_95: float  # 95% Value at Risk (daily)
    var_99: float  # 99% Value at Risk (daily)
    max_drawdown: float  # Current drawdown from high water mark
    health_factors: Dict[str, float]  # lending positions health
    liquidation_risk: float  # 0-1, probability of liquidation
    overall_risk_score: int  # 0-100


@dataclass 
class RiskAssessment:
    """Assessment of a proposed action."""
    decision_id: str
    agent_id: str
    proposed_action: str
    risk_level: RiskLevel
    risk_score: int
    approved: bool
    veto_reason: Optional[str]
    warnings: List[str]
    recommendations: List[str]
    timestamp: datetime


class RiskManagerAgent(BaseAgent):
    """
    Master risk management agent that:
    - Monitors portfolio risk in real-time
    - Reviews and can veto other agents' decisions
    - Enforces risk limits
    - Triggers emergency actions when needed
    """
    
    def __init__(self, agent_id: str):
        config = agent_type_config.RISK_MANAGER
        super().__init__(
            agent_id=agent_id,
            agent_type="risk_manager",
            description=config["description"],
            risk_tolerance=config["risk_tolerance"],
        )
        self.max_portfolio_var = config["max_portfolio_var"]
        self.correlation_threshold = config["correlation_threshold"]
        self.can_veto = config["can_veto"]
        
        # Track all agents under supervision
        self.supervised_agents: Dict[str, BaseAgent] = {}
        self.pending_reviews: List[AgentDecision] = []
        self.veto_history: List[RiskAssessment] = []
        
        # Risk thresholds
        self.risk_thresholds = {
            RiskLevel.LOW: 30,
            RiskLevel.MEDIUM: 50,
            RiskLevel.HIGH: 70,
            RiskLevel.CRITICAL: 85,
        }
    
    def register_agent(self, agent: BaseAgent):
        """Register an agent for supervision."""
        self.supervised_agents[agent.agent_id] = agent
        logger.info(f"Risk Manager now supervising: {agent.agent_id}")
    
    def _build_analysis_prompt(self, context: MarketContext) -> str:
        """Build risk analysis prompt."""
        
        portfolio_data = context.protocol_data.get("portfolio", {})
        risk_metrics = context.protocol_data.get("risk_metrics", {})
        pending_decisions = context.protocol_data.get("pending_decisions", [])
        
        return f"""
## Risk Manager Analysis

### Current Market Conditions
- Timestamp: {context.timestamp.isoformat()}
- ETH Price: ${context.eth_price_usd:,.2f}
- Gas Price: {context.gas_price_gwei:.1f} gwei
- Market Sentiment: {context.market_sentiment}
- Volatility Index: {context.volatility_index:.2f}

### Portfolio Overview
{self._format_portfolio(portfolio_data)}

### Risk Metrics
{self._format_risk_metrics(risk_metrics)}

### Pending Agent Decisions to Review
{self._format_pending_decisions(pending_decisions)}

### Your Task as Risk Manager

1. Assess the overall portfolio risk
2. Review any pending decisions from other agents
3. Identify any immediate risks that need attention
4. Recommend risk mitigation actions if needed

Risk Limits:
- Maximum Portfolio VaR (95%): {self.max_portfolio_var * 100}%
- Maximum Single Position: {settings.MAX_SINGLE_TRADE_PERCENT * 100}%
- Maximum Protocol Exposure: {settings.MAX_PROTOCOL_EXPOSURE * 100}%
- Maximum Drawdown: {settings.MAX_DRAWDOWN_PERCENT * 100}%
- Minimum Health Factor: {settings.MIN_HEALTH_FACTOR}

You have VETO power over high-risk decisions. Use it wisely.

Respond with:
- Overall risk assessment
- Any decisions you want to VETO (with reasons)
- Recommended actions to reduce risk
- Any ALERTS that need human attention
"""
    
    def _format_portfolio(self, portfolio: Dict) -> str:
        """Format portfolio data for prompt."""
        if not portfolio:
            return "Portfolio data unavailable."
        
        lines = [f"Total Value: ${portfolio.get('total_value', 0):,.2f}"]
        
        positions = portfolio.get('positions', {})
        for protocol, value in positions.items():
            pct = (value / portfolio.get('total_value', 1)) * 100
            lines.append(f"- {protocol}: ${value:,.2f} ({pct:.1f}%)")
        
        return "\n".join(lines)
    
    def _format_risk_metrics(self, metrics: Dict) -> str:
        """Format risk metrics for prompt."""
        if not metrics:
            return "Risk metrics unavailable."
        
        return f"""
- VaR (95%): {metrics.get('var_95', 0) * 100:.2f}%
- VaR (99%): {metrics.get('var_99', 0) * 100:.2f}%
- Current Drawdown: {metrics.get('drawdown', 0) * 100:.2f}%
- Concentration Score: {metrics.get('concentration', 0):.2f}
- Correlation Risk: {metrics.get('correlation', 0):.2f}
- Liquidation Risk: {metrics.get('liquidation_risk', 0) * 100:.2f}%
- Overall Risk Score: {metrics.get('risk_score', 50)}/100
"""
    
    def _format_pending_decisions(self, decisions: List) -> str:
        """Format pending decisions for review."""
        if not decisions:
            return "No pending decisions to review."
        
        lines = []
        for d in decisions:
            lines.append(
                f"- [{d.get('agent_type', 'unknown')}] {d.get('action', 'N/A')}: "
                f"${d.get('amount', 0):,.2f} on {d.get('protocol', 'N/A')} "
                f"(confidence: {d.get('confidence', 0):.0%}, risk: {d.get('risk_score', 50)})"
            )
        
        return "\n".join(lines)
    
    async def review_decision(self, decision: AgentDecision) -> RiskAssessment:
        """
        Review a decision from another agent.
        Can approve, modify, or veto.
        """
        logger.info(f"Risk Manager reviewing decision from {decision.agent_id}")
        
        warnings = []
        recommendations = []
        veto_reason = None
        
        # Check risk score
        if decision.risk_score >= self.risk_thresholds[RiskLevel.CRITICAL]:
            veto_reason = f"Risk score {decision.risk_score} exceeds critical threshold"
            risk_level = RiskLevel.CRITICAL
        elif decision.risk_score >= self.risk_thresholds[RiskLevel.HIGH]:
            warnings.append(f"High risk score: {decision.risk_score}")
            risk_level = RiskLevel.HIGH
        elif decision.risk_score >= self.risk_thresholds[RiskLevel.MEDIUM]:
            risk_level = RiskLevel.MEDIUM
        else:
            risk_level = RiskLevel.LOW
        
        # Check amount limits
        if decision.amount and decision.amount > settings.HUMAN_APPROVAL_THRESHOLD_USD:
            if not decision.requires_approval:
                warnings.append(
                    f"Large trade (${decision.amount:,.2f}) should require approval"
                )
                recommendations.append("Queue for human approval")
        
        # Check confidence
        if decision.confidence < 0.5:
            warnings.append(f"Low confidence: {decision.confidence:.0%}")
            if decision.confidence < 0.3:
                veto_reason = "Confidence too low for execution"
        
        # Final decision
        approved = veto_reason is None
        
        assessment = RiskAssessment(
            decision_id=f"{decision.agent_id}_{decision.timestamp.timestamp()}",
            agent_id=decision.agent_id,
            proposed_action=decision.action or "HOLD",
            risk_level=risk_level,
            risk_score=decision.risk_score,
            approved=approved,
            veto_reason=veto_reason,
            warnings=warnings,
            recommendations=recommendations,
            timestamp=datetime.utcnow(),
        )
        
        if not approved:
            self.veto_history.append(assessment)
            logger.warning(
                f"Risk Manager VETOED decision from {decision.agent_id}: {veto_reason}"
            )
        else:
            logger.info(f"Risk Manager APPROVED decision from {decision.agent_id}")
        
        return assessment
    
    async def execute(self, decision: AgentDecision) -> Tuple[bool, str]:
        """Execute risk management actions."""
        if decision.decision_type == DecisionType.VETO:
            return True, "Veto recorded"
        
        if decision.decision_type == DecisionType.ALERT:
            # Send alert (would integrate with notification system)
            logger.warning(f"RISK ALERT: {decision.reasoning}")
            return True, "Alert sent"
        
        if decision.decision_type == DecisionType.EXECUTE:
            # Risk manager might execute emergency actions like:
            # - Reducing positions
            # - Adding collateral
            # - Pausing other agents
            self.status = AgentStatus.EXECUTING
            
            logger.info(f"Risk Manager executing: {decision.action}")
            
            self.last_execution = datetime.utcnow()
            self.status = AgentStatus.IDLE
            return True, f"Executed risk action: {decision.action}"
        
        return True, "No action required"
    
    def calculate_portfolio_risk(
        self,
        positions: Dict[str, float],
        price_history: Dict[str, List[float]],
        health_factors: Dict[str, float]
    ) -> PortfolioRisk:
        """
        Calculate comprehensive portfolio risk metrics.
        """
        total_value = sum(positions.values())
        
        # Concentration risk (Herfindahl index)
        if total_value > 0:
            weights = [v / total_value for v in positions.values()]
            concentration = sum(w ** 2 for w in weights)
        else:
            concentration = 0
        
        # Value at Risk (simplified - would use proper historical simulation)
        var_95 = 0.05  # Placeholder
        var_99 = 0.08  # Placeholder
        
        if price_history:
            # Calculate returns and VaR
            try:
                returns = []
                for asset, prices in price_history.items():
                    if len(prices) > 1:
                        asset_returns = np.diff(prices) / prices[:-1]
                        returns.extend(asset_returns)
                
                if returns:
                    var_95 = abs(np.percentile(returns, 5))
                    var_99 = abs(np.percentile(returns, 1))
            except Exception as e:
                logger.warning(f"VaR calculation error: {e}")
        
        # Correlation risk (simplified)
        correlation_risk = 0.5  # Would calculate from price correlations
        
        # Liquidation risk
        min_health = min(health_factors.values()) if health_factors else 999
        if min_health < 1.0:
            liquidation_risk = 1.0
        elif min_health < 1.2:
            liquidation_risk = 0.8
        elif min_health < 1.5:
            liquidation_risk = 0.4
        elif min_health < 2.0:
            liquidation_risk = 0.1
        else:
            liquidation_risk = 0.01
        
        # Overall risk score (weighted average)
        overall_score = int(
            concentration * 20 +
            var_95 * 200 +
            correlation_risk * 20 +
            liquidation_risk * 40
        )
        overall_score = min(100, max(0, overall_score))
        
        return PortfolioRisk(
            total_value_usd=total_value,
            positions=positions,
            concentration_risk=concentration,
            correlation_risk=correlation_risk,
            var_95=var_95,
            var_99=var_99,
            max_drawdown=0,  # Would track from high water mark
            health_factors=health_factors,
            liquidation_risk=liquidation_risk,
            overall_risk_score=overall_score,
        )
    
    async def emergency_shutdown(self, reason: str):
        """
        Emergency shutdown of all agents.
        Called when critical risk threshold is breached.
        """
        logger.critical(f"EMERGENCY SHUTDOWN: {reason}")
        
        # Pause all supervised agents
        for agent_id, agent in self.supervised_agents.items():
            agent.pause()
            logger.warning(f"Paused agent: {agent_id}")
        
        # Would also:
        # - Pause smart contract operations
        # - Send alerts to human operators
        # - Log incident for review
        
        return True
    
    def get_risk_report(self) -> Dict[str, Any]:
        """Generate comprehensive risk report."""
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "supervised_agents": list(self.supervised_agents.keys()),
            "recent_vetos": len([v for v in self.veto_history 
                               if v.timestamp > datetime.utcnow() - timedelta(days=1)]),
            "pending_reviews": len(self.pending_reviews),
            "status": self.status.value,
        }
