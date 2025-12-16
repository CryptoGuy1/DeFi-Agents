"""
Portfolio Rebalancer Agent
==========================
Maintains target portfolio allocation across protocols and assets.
"""

import asyncio
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from decimal import Decimal

from .base_agent import (
    BaseAgent,
    MarketContext,
    AgentDecision,
    DecisionType,
)


@dataclass
class AllocationTarget:
    """Target allocation for an asset or protocol."""
    name: str
    target_percent: float
    min_percent: float
    max_percent: float
    current_percent: float
    current_value_usd: Decimal
    deviation: float  # Current deviation from target


@dataclass
class RebalanceAction:
    """A single rebalancing action."""
    from_asset: str
    from_protocol: str
    to_asset: str
    to_protocol: str
    amount_usd: Decimal
    reason: str


class RebalancerAgent(BaseAgent):
    """
    Agent that maintains target portfolio allocations.
    
    Responsibilities:
    - Monitor current vs target allocations
    - Detect when rebalancing is needed
    - Calculate optimal rebalancing trades
    - Execute rebalancing with minimal slippage
    """
    
    def __init__(self, agent_id: str):
        super().__init__(agent_id, "rebalancer")
        
        # Default target allocations (can be configured)
        self.target_allocations = {
            "stablecoins": {"target": 0.40, "min": 0.30, "max": 0.50},
            "eth": {"target": 0.30, "min": 0.20, "max": 0.40},
            "defi_tokens": {"target": 0.20, "min": 0.10, "max": 0.30},
            "cash": {"target": 0.10, "min": 0.05, "max": 0.20},
        }
        
        # Protocol allocations
        self.protocol_allocations = {
            "aave": {"target": 0.35, "min": 0.20, "max": 0.50},
            "compound": {"target": 0.25, "min": 0.15, "max": 0.40},
            "curve": {"target": 0.25, "min": 0.10, "max": 0.40},
            "uniswap": {"target": 0.15, "min": 0.05, "max": 0.30},
        }
        
        # Rebalancing thresholds
        self.rebalance_threshold = 0.05  # 5% deviation triggers rebalance
        self.min_trade_size_usd = 1000  # Minimum trade to justify gas
        self.max_slippage = 0.005  # 0.5% max slippage
        
    def _build_system_prompt(self) -> str:
        target_str = "\n".join([
            f"  - {k}: {v['target']:.0%} (range: {v['min']:.0%}-{v['max']:.0%})"
            for k, v in self.target_allocations.items()
        ])
        
        return f"""You are a Portfolio Rebalancer AI agent for a DeFi portfolio.

Your role is to:
1. Monitor current portfolio allocations vs targets
2. Identify when rebalancing is needed
3. Calculate optimal rebalancing trades
4. Execute rebalancing while minimizing costs

Target Asset Allocations:
{target_str}

Rebalancing Rules:
- Trigger rebalance when any asset deviates by more than {self.rebalance_threshold:.0%}
- Minimum trade size: ${self.min_trade_size_usd:,}
- Maximum slippage tolerance: {self.max_slippage:.2%}
- Consider gas costs in all decisions

You MUST respond with a JSON object containing:
{{
    "decision": "EXECUTE" | "HOLD" | "QUEUE_FOR_APPROVAL",
    "action": "rebalance" | null,
    "trades": [
        {{
            "from_asset": string,
            "from_protocol": string,
            "to_asset": string,
            "to_protocol": string,
            "amount_usd": number
        }}
    ],
    "expected_outcome": string,
    "reasoning": string,
    "confidence": 0.0-1.0,
    "risk_score": 0-100,
    "warnings": []
}}

Focus on maintaining risk-adjusted returns while staying within allocation bounds."""

    def _build_analysis_prompt(self, context: MarketContext) -> str:
        current_allocations = self._calculate_current_allocations(context)
        deviations = self._format_deviations(current_allocations)
        recent_rebalances = self._get_recent_rebalances()
        
        return f"""Analyze the portfolio for rebalancing needs:

CURRENT ALLOCATIONS VS TARGETS:
{deviations}

TOTAL PORTFOLIO VALUE: ${context.protocol_data.get('total_value', 0):,.2f}

MARKET CONDITIONS:
- ETH Price: ${context.eth_price_usd:,.2f}
- Volatility: {context.volatility_index:.2%}
- Gas Price: {context.gas_price_gwei:.1f} gwei
- Market Sentiment: {context.market_sentiment}

RECENT REBALANCES:
{recent_rebalances}

LIQUIDITY AVAILABLE:
{self._format_liquidity(context.protocol_data.get('liquidity', {}))}

Evaluate:
1. Which allocations are outside their target ranges?
2. Is rebalancing justified given current gas costs?
3. What trades would bring the portfolio back to target?
4. Should any trades be batched for efficiency?"""

    def _calculate_current_allocations(self, context: MarketContext) -> Dict[str, AllocationTarget]:
        """Calculate current vs target allocations."""
        portfolio = context.protocol_data.get("portfolio", {})
        total_value = portfolio.get("total_value", 0)
        
        if total_value == 0:
            return {}
        
        positions = portfolio.get("positions", {})
        allocations = {}
        
        # Calculate asset allocations
        for asset_type, target_config in self.target_allocations.items():
            # Sum up positions belonging to this asset type
            current_value = sum(
                v for k, v in positions.items()
                if self._asset_belongs_to_type(k, asset_type)
            )
            
            current_percent = current_value / total_value if total_value > 0 else 0
            
            allocations[asset_type] = AllocationTarget(
                name=asset_type,
                target_percent=target_config["target"],
                min_percent=target_config["min"],
                max_percent=target_config["max"],
                current_percent=current_percent,
                current_value_usd=Decimal(str(current_value)),
                deviation=current_percent - target_config["target"],
            )
        
        return allocations

    def _asset_belongs_to_type(self, position_name: str, asset_type: str) -> bool:
        """Determine if a position belongs to an asset type."""
        position_lower = position_name.lower()
        
        if asset_type == "stablecoins":
            return any(s in position_lower for s in ["usdc", "usdt", "dai", "frax"])
        elif asset_type == "eth":
            return "eth" in position_lower and "steth" not in position_lower
        elif asset_type == "defi_tokens":
            return any(s in position_lower for s in ["uni", "aave", "comp", "crv", "ldo"])
        elif asset_type == "cash":
            return "cash" in position_lower or position_lower == "idle"
        
        return False

    def _format_deviations(self, allocations: Dict[str, AllocationTarget]) -> str:
        """Format allocation deviations for display."""
        lines = []
        for name, alloc in allocations.items():
            status = "✅" if abs(alloc.deviation) < self.rebalance_threshold else "⚠️"
            direction = "↑" if alloc.deviation > 0 else "↓" if alloc.deviation < 0 else "="
            
            lines.append(
                f"{status} {name.title()}: {alloc.current_percent:.1%} "
                f"(target: {alloc.target_percent:.1%}) "
                f"[{direction}{abs(alloc.deviation):.1%}]"
            )
        
        return "\n".join(lines)

    def _get_recent_rebalances(self) -> str:
        """Get recent rebalancing actions from memory."""
        recent = [
            d for d in self.memory.decisions[-10:]
            if d.decision_type == DecisionType.EXECUTE
        ]
        
        if not recent:
            return "No recent rebalances"
        
        lines = []
        for decision in recent[-3:]:
            lines.append(
                f"- {decision.timestamp.strftime('%Y-%m-%d %H:%M')}: {decision.action}"
            )
        
        return "\n".join(lines)

    def _format_liquidity(self, liquidity: Dict) -> str:
        """Format available liquidity."""
        if not liquidity:
            return "No liquidity data available"
        
        lines = []
        for protocol, pools in liquidity.items():
            lines.append(f"  {protocol}:")
            for pool, amount in pools.items():
                lines.append(f"    - {pool}: ${amount:,.0f}")
        
        return "\n".join(lines)

    async def execute(self, decision: AgentDecision) -> Tuple[bool, Dict]:
        """Execute the rebalancing trades."""
        if decision.decision_type != DecisionType.EXECUTE:
            return True, {"message": "No rebalancing needed"}
        
        try:
            trades = decision.context_hash  # Trades stored here for now
            
            if not trades:
                return True, {"message": "No trades to execute"}
            
            results = []
            for trade in trades:
                result = await self._execute_single_trade(trade)
                results.append(result)
            
            return True, {
                "trades_executed": len(results),
                "results": results,
            }
            
        except Exception as e:
            self.logger.error(f"Rebalancing execution failed: {e}")
            return False, {"error": str(e)}

    async def _execute_single_trade(self, trade: Dict) -> Dict:
        """Execute a single rebalancing trade."""
        self.logger.info(
            f"Rebalancing: {trade['from_asset']} -> {trade['to_asset']} "
            f"(${trade['amount_usd']:,.2f})"
        )
        
        # In production: Execute via DEX aggregator
        # For now, simulate success
        return {
            "from": trade["from_asset"],
            "to": trade["to_asset"],
            "amount": trade["amount_usd"],
            "status": "success",
            "tx_hash": "0x...",
        }

    def calculate_rebalancing_trades(
        self,
        allocations: Dict[str, AllocationTarget],
        total_value: Decimal
    ) -> List[RebalanceAction]:
        """
        Calculate the trades needed to rebalance the portfolio.
        
        Uses a simple algorithm:
        1. Find over-allocated assets
        2. Find under-allocated assets
        3. Match sells to buys
        """
        over_allocated = []
        under_allocated = []
        
        for name, alloc in allocations.items():
            if alloc.deviation > self.rebalance_threshold:
                # Need to sell
                excess_value = alloc.deviation * float(total_value)
                over_allocated.append((name, excess_value))
            elif alloc.deviation < -self.rebalance_threshold:
                # Need to buy
                deficit_value = abs(alloc.deviation) * float(total_value)
                under_allocated.append((name, deficit_value))
        
        # Sort by amount
        over_allocated.sort(key=lambda x: x[1], reverse=True)
        under_allocated.sort(key=lambda x: x[1], reverse=True)
        
        # Generate trades
        trades = []
        for sell_asset, sell_amount in over_allocated:
            remaining_sell = sell_amount
            
            for i, (buy_asset, buy_amount) in enumerate(under_allocated):
                if remaining_sell <= 0:
                    break
                if buy_amount <= 0:
                    continue
                
                trade_amount = min(remaining_sell, buy_amount)
                
                if trade_amount >= self.min_trade_size_usd:
                    trades.append(RebalanceAction(
                        from_asset=sell_asset,
                        from_protocol="current",  # Would be determined by positions
                        to_asset=buy_asset,
                        to_protocol="optimal",  # Would be determined by yields
                        amount_usd=Decimal(str(trade_amount)),
                        reason=f"Rebalance {sell_asset} -> {buy_asset}",
                    ))
                
                remaining_sell -= trade_amount
                under_allocated[i] = (buy_asset, buy_amount - trade_amount)
        
        return trades

    def needs_rebalancing(self, allocations: Dict[str, AllocationTarget]) -> bool:
        """Check if any allocation is outside acceptable range."""
        for alloc in allocations.values():
            if abs(alloc.deviation) > self.rebalance_threshold:
                return True
        return False

    def set_target_allocations(self, new_targets: Dict[str, Dict[str, float]]):
        """Update target allocations."""
        self.target_allocations = new_targets
        self.logger.info(f"Updated target allocations: {new_targets}")
