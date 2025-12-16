"""
Liquidation Protector Agent
===========================
Agent that monitors lending positions and takes action to prevent liquidation.
"""

from datetime import datetime
from typing import Dict, Any, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

from loguru import logger

from crews.base_agent import (
    BaseAgent, MarketContext, AgentDecision, DecisionType, AgentStatus
)
from config.settings import settings, agent_type_config


class HealthStatus(str, Enum):
    """Health factor status levels."""
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    LIQUIDATABLE = "liquidatable"


@dataclass
class LendingPosition:
    """Represents a lending position."""
    protocol: str
    account: str
    collateral_asset: str
    collateral_amount: float
    collateral_value_usd: float
    debt_asset: str
    debt_amount: float
    debt_value_usd: float
    health_factor: float
    liquidation_threshold: float
    current_ltv: float
    max_ltv: float
    

@dataclass
class ProtectionAction:
    """Recommended protection action."""
    action_type: str  # "add_collateral", "repay_debt", "swap_collateral"
    protocol: str
    asset: str
    amount: float
    estimated_new_health: float
    gas_cost_usd: float
    urgency: str  # "low", "medium", "high", "critical"


class LiquidationProtectorAgent(BaseAgent):
    """
    Agent that monitors lending positions across protocols
    and takes protective action when health factors drop.
    
    Actions:
    - Add collateral
    - Repay debt
    - Swap to safer collateral
    - Alert for manual intervention
    """
    
    def __init__(self, agent_id: str):
        config = agent_type_config.LIQUIDATION_PROTECTOR
        super().__init__(
            agent_id=agent_id,
            agent_type="liquidation_protector",
            description=config["description"],
            risk_tolerance=config["risk_tolerance"],
        )
        self.health_factor_target = config["health_factor_target"]
        self.health_factor_warning = config["health_factor_warning"]
        self.health_factor_critical = config["health_factor_critical"]
        self.supported_protocols = config["protocols"]
        
        # Track monitored positions
        self.monitored_positions: Dict[str, LendingPosition] = {}
        self.protection_history: List[Dict] = []
    
    def _build_analysis_prompt(self, context: MarketContext) -> str:
        """Build liquidation protection analysis prompt."""
        
        positions = context.protocol_data.get("lending_positions", [])
        price_changes = context.protocol_data.get("price_changes_24h", {})
        volatility = context.protocol_data.get("asset_volatility", {})
        
        return f"""
## Liquidation Protection Analysis

### Market Conditions
- Timestamp: {context.timestamp.isoformat()}
- ETH Price: ${context.eth_price_usd:,.2f}
- Gas Price: {context.gas_price_gwei:.1f} gwei
- Market Volatility: {context.volatility_index:.2f}
- Market Sentiment: {context.market_sentiment}

### 24h Price Changes
{self._format_price_changes(price_changes)}

### Asset Volatility (30d)
{self._format_volatility(volatility)}

### Active Lending Positions
{self._format_positions(positions)}

### Health Factor Thresholds
- Target: {self.health_factor_target}
- Warning: {self.health_factor_warning}
- Critical: {self.health_factor_critical}
- Liquidation: 1.0

### Your Task

1. Analyze each position's health factor and risk
2. Consider price volatility and potential for rapid decline
3. Factor in gas costs for protective actions
4. Recommend appropriate actions for at-risk positions

Priority Actions:
- Health < 1.2: CRITICAL - Immediate action required
- Health < 1.5: WARNING - Prepare protective action
- Health < 2.0: MONITOR - Track closely
- Health >= 2.0: HEALTHY - No action needed

For each at-risk position, recommend:
- Action type (add_collateral, repay_debt, or swap_collateral)
- Amount needed to restore target health factor
- Urgency level

Respond with your analysis in JSON format.
"""
    
    def _format_price_changes(self, changes: Dict) -> str:
        """Format 24h price changes."""
        if not changes:
            return "Price data unavailable."
        
        lines = []
        for asset, change in changes.items():
            emoji = "🟢" if change >= 0 else "🔴"
            lines.append(f"- {asset}: {emoji} {change:+.2f}%")
        
        return "\n".join(lines) if lines else "No price data."
    
    def _format_volatility(self, volatility: Dict) -> str:
        """Format asset volatility data."""
        if not volatility:
            return "Volatility data unavailable."
        
        lines = []
        for asset, vol in volatility.items():
            risk = "High" if vol > 0.5 else "Medium" if vol > 0.3 else "Low"
            lines.append(f"- {asset}: {vol:.1%} ({risk} risk)")
        
        return "\n".join(lines) if lines else "No volatility data."
    
    def _format_positions(self, positions: List) -> str:
        """Format lending positions for analysis."""
        if not positions:
            return "No active lending positions."
        
        lines = []
        for pos in positions:
            health = pos.get('health_factor', 0)
            status = self._get_health_status(health)
            
            status_emoji = {
                HealthStatus.HEALTHY: "✅",
                HealthStatus.WARNING: "⚠️",
                HealthStatus.CRITICAL: "🚨",
                HealthStatus.LIQUIDATABLE: "💀",
            }
            
            lines.append(f"""
**{pos.get('protocol', 'Unknown')}** {status_emoji.get(status, '❓')}
- Collateral: {pos.get('collateral_amount', 0):.4f} {pos.get('collateral_asset', '?')} (${pos.get('collateral_value_usd', 0):,.2f})
- Debt: {pos.get('debt_amount', 0):.4f} {pos.get('debt_asset', '?')} (${pos.get('debt_value_usd', 0):,.2f})
- Health Factor: {health:.2f} ({status.value})
- Current LTV: {pos.get('current_ltv', 0):.1%}
- Liquidation Threshold: {pos.get('liquidation_threshold', 0):.1%}
""")
        
        return "\n".join(lines)
    
    def _get_health_status(self, health_factor: float) -> HealthStatus:
        """Determine health status from health factor."""
        if health_factor < 1.0:
            return HealthStatus.LIQUIDATABLE
        elif health_factor < self.health_factor_critical:
            return HealthStatus.CRITICAL
        elif health_factor < self.health_factor_warning:
            return HealthStatus.WARNING
        else:
            return HealthStatus.HEALTHY
    
    async def execute(self, decision: AgentDecision) -> Tuple[bool, str]:
        """Execute a protection action."""
        if decision.decision_type == DecisionType.ALERT:
            logger.warning(f"LIQUIDATION ALERT: {decision.reasoning}")
            return True, "Alert sent to operators"
        
        if decision.decision_type != DecisionType.EXECUTE:
            return True, "No action required"
        
        self.status = AgentStatus.EXECUTING
        
        try:
            logger.info(
                f"Liquidation Protector executing: {decision.action} "
                f"on {decision.target_protocol}"
            )
            
            # In production, this would:
            # 1. Check current health factor
            # 2. Calculate exact amounts needed
            # 3. Execute protection transaction
            # 4. Verify new health factor
            
            self.protection_history.append({
                "timestamp": datetime.utcnow(),
                "action": decision.action,
                "protocol": decision.target_protocol,
                "amount": decision.amount,
                "reasoning": decision.reasoning,
            })
            
            self.last_execution = datetime.utcnow()
            self.status = AgentStatus.IDLE
            
            return True, f"Protection executed: {decision.action}"
            
        except Exception as e:
            logger.error(f"Protection execution failed: {e}")
            self.status = AgentStatus.ERROR
            return False, str(e)
    
    def calculate_protection_amount(
        self,
        position: LendingPosition,
        target_health: float,
        action_type: str
    ) -> float:
        """
        Calculate amount needed to restore target health factor.
        
        Health Factor = (Collateral * Liquidation Threshold) / Debt
        """
        current_health = position.health_factor
        
        if current_health >= target_health:
            return 0
        
        if action_type == "add_collateral":
            # New collateral needed: (Target HF * Debt) / Liq Threshold - Current Collateral
            target_collateral_value = (target_health * position.debt_value_usd) / position.liquidation_threshold
            additional_needed = target_collateral_value - position.collateral_value_usd
            return max(0, additional_needed)
        
        elif action_type == "repay_debt":
            # Debt to repay: Current Debt - (Collateral * Liq Threshold) / Target HF
            target_debt = (position.collateral_value_usd * position.liquidation_threshold) / target_health
            repay_amount = position.debt_value_usd - target_debt
            return max(0, repay_amount)
        
        return 0
    
    def get_recommended_action(
        self,
        position: LendingPosition,
        available_assets: Dict[str, float]
    ) -> Optional[ProtectionAction]:
        """
        Determine the best protection action for a position.
        """
        status = self._get_health_status(position.health_factor)
        
        if status == HealthStatus.HEALTHY:
            return None
        
        urgency_map = {
            HealthStatus.LIQUIDATABLE: "critical",
            HealthStatus.CRITICAL: "high",
            HealthStatus.WARNING: "medium",
        }
        
        # Calculate amounts for each action type
        add_collateral_amount = self.calculate_protection_amount(
            position, self.health_factor_target, "add_collateral"
        )
        repay_debt_amount = self.calculate_protection_amount(
            position, self.health_factor_target, "repay_debt"
        )
        
        # Check what's available
        collateral_available = available_assets.get(position.collateral_asset, 0)
        debt_asset_available = available_assets.get(position.debt_asset, 0)
        
        # Prefer repaying debt if we have the asset
        if debt_asset_available >= repay_debt_amount and repay_debt_amount > 0:
            return ProtectionAction(
                action_type="repay_debt",
                protocol=position.protocol,
                asset=position.debt_asset,
                amount=repay_debt_amount,
                estimated_new_health=self.health_factor_target,
                gas_cost_usd=15.0,  # Estimated
                urgency=urgency_map.get(status, "low"),
            )
        
        # Otherwise try adding collateral
        if collateral_available >= add_collateral_amount and add_collateral_amount > 0:
            return ProtectionAction(
                action_type="add_collateral",
                protocol=position.protocol,
                asset=position.collateral_asset,
                amount=add_collateral_amount,
                estimated_new_health=self.health_factor_target,
                gas_cost_usd=15.0,
                urgency=urgency_map.get(status, "low"),
            )
        
        # No direct action available - recommend swap or alert
        return ProtectionAction(
            action_type="swap_collateral",
            protocol=position.protocol,
            asset=position.collateral_asset,
            amount=add_collateral_amount,
            estimated_new_health=self.health_factor_target,
            gas_cost_usd=30.0,  # Higher for swap
            urgency=urgency_map.get(status, "low"),
        )
    
    async def monitor_position(self, position: LendingPosition) -> Dict[str, Any]:
        """
        Continuously monitor a single position.
        Returns monitoring status and any recommended actions.
        """
        status = self._get_health_status(position.health_factor)
        
        result = {
            "position_id": f"{position.protocol}_{position.account}",
            "health_factor": position.health_factor,
            "status": status.value,
            "requires_action": status in [HealthStatus.CRITICAL, HealthStatus.LIQUIDATABLE],
            "recommended_action": None,
        }
        
        if status in [HealthStatus.WARNING, HealthStatus.CRITICAL, HealthStatus.LIQUIDATABLE]:
            # Calculate protection needed
            repay_amount = self.calculate_protection_amount(
                position, self.health_factor_target, "repay_debt"
            )
            result["recommended_action"] = {
                "type": "repay_debt",
                "amount": repay_amount,
                "urgency": "critical" if status == HealthStatus.LIQUIDATABLE else "high",
            }
        
        return result
