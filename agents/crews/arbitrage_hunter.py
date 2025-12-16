"""
Arbitrage Hunter Agent
======================
Agent that detects and executes arbitrage opportunities across DEXes.
"""

from datetime import datetime
from typing import Dict, Any, List, Tuple, Optional
from dataclasses import dataclass
from decimal import Decimal

from loguru import logger

from crews.base_agent import (
    BaseAgent, MarketContext, AgentDecision, DecisionType, AgentStatus
)
from config.settings import settings, agent_type_config


@dataclass
class ArbitrageOpportunity:
    """Represents an arbitrage opportunity."""
    id: str
    token_in: str
    token_out: str
    buy_dex: str
    sell_dex: str
    buy_price: float
    sell_price: float
    profit_percent: float
    profit_usd: float
    max_size_usd: float
    gas_cost_usd: float
    net_profit_usd: float
    path: List[str]
    expires_at: datetime
    is_flash_loan: bool


class ArbitrageHunterAgent(BaseAgent):
    """
    Agent that scans for price discrepancies across DEXes
    and executes profitable arbitrage trades.
    
    Strategies:
    - Simple two-leg arbitrage (buy low, sell high)
    - Triangular arbitrage
    - Flash loan arbitrage for capital efficiency
    """
    
    def __init__(self, agent_id: str):
        config = agent_type_config.ARBITRAGE_HUNTER
        super().__init__(
            agent_id=agent_id,
            agent_type="arbitrage_hunter",
            description=config["description"],
            risk_tolerance=config["risk_tolerance"],
        )
        self.min_profit_threshold = config["min_profit_threshold"]
        self.max_slippage = config["max_slippage"]
        self.supported_dexes = config["protocols"]
        
        # Track opportunities
        self.active_opportunities: List[ArbitrageOpportunity] = []
        self.executed_arbs: List[Dict] = []
    
    def _build_analysis_prompt(self, context: MarketContext) -> str:
        """Build arbitrage analysis prompt."""
        
        price_data = context.protocol_data.get("prices", {})
        liquidity_data = context.protocol_data.get("liquidity", {})
        opportunities = context.protocol_data.get("arb_opportunities", [])
        
        return f"""
## Arbitrage Analysis

### Market Conditions
- Timestamp: {context.timestamp.isoformat()}
- ETH Price: ${context.eth_price_usd:,.2f}
- Gas Price: {context.gas_price_gwei:.1f} gwei (${self._estimate_gas_cost(context.gas_price_gwei):,.2f} per swap)
- Market Sentiment: {context.market_sentiment}
- Volatility: {context.volatility_index:.2f}

### DEX Price Comparison
{self._format_price_comparison(price_data)}

### Detected Opportunities
{self._format_opportunities(opportunities)}

### Liquidity Analysis
{self._format_liquidity(liquidity_data)}

### Your Task

Analyze the price data and identify any profitable arbitrage opportunities.

Requirements:
- Minimum profit after gas: {self.min_profit_threshold * 100}%
- Maximum slippage tolerance: {self.max_slippage * 100}%
- Consider liquidity depth for size constraints
- Factor in execution risk (prices can change)
- Consider flash loans for larger opportunities

Execution Priority:
1. Safety first - ensure profit covers all costs
2. Speed matters - opportunities are fleeting
3. Size appropriately - don't exceed liquidity

If you find a profitable opportunity, recommend EXECUTE with specific parameters.
If no opportunities meet criteria, recommend HOLD.

Respond with your analysis in JSON format.
"""
    
    def _format_price_comparison(self, prices: Dict) -> str:
        """Format price comparison across DEXes."""
        if not prices:
            return "Price data unavailable."
        
        lines = []
        for pair, dex_prices in prices.items():
            lines.append(f"\n**{pair}**")
            if isinstance(dex_prices, dict):
                sorted_prices = sorted(dex_prices.items(), key=lambda x: x[1])
                for dex, price in sorted_prices:
                    lines.append(f"  - {dex}: ${price:,.6f}")
                
                if len(sorted_prices) >= 2:
                    low = sorted_prices[0][1]
                    high = sorted_prices[-1][1]
                    spread = ((high - low) / low) * 100
                    lines.append(f"  - Spread: {spread:.4f}%")
        
        return "\n".join(lines) if lines else "No price comparisons available."
    
    def _format_opportunities(self, opportunities: List) -> str:
        """Format detected arbitrage opportunities."""
        if not opportunities:
            return "No opportunities detected."
        
        lines = []
        for opp in opportunities:
            net_profit = opp.get('net_profit_usd', 0)
            status = "✅ PROFITABLE" if net_profit > 0 else "❌ NOT PROFITABLE"
            
            lines.append(
                f"\n{status}\n"
                f"- Path: {opp.get('path', 'N/A')}\n"
                f"- Buy at: {opp.get('buy_dex')} @ ${opp.get('buy_price', 0):,.6f}\n"
                f"- Sell at: {opp.get('sell_dex')} @ ${opp.get('sell_price', 0):,.6f}\n"
                f"- Gross Profit: {opp.get('profit_percent', 0):.4f}%\n"
                f"- Gas Cost: ${opp.get('gas_cost_usd', 0):,.2f}\n"
                f"- Net Profit: ${net_profit:,.2f}\n"
                f"- Max Size: ${opp.get('max_size_usd', 0):,.2f}"
            )
        
        return "\n".join(lines)
    
    def _format_liquidity(self, liquidity: Dict) -> str:
        """Format liquidity data."""
        if not liquidity:
            return "Liquidity data unavailable."
        
        lines = []
        for dex, pools in liquidity.items():
            lines.append(f"\n**{dex}**")
            if isinstance(pools, dict):
                for pool, data in pools.items():
                    tvl = data.get('tvl', 0) if isinstance(data, dict) else data
                    lines.append(f"  - {pool}: ${tvl:,.0f} TVL")
        
        return "\n".join(lines) if lines else "No liquidity data."
    
    def _estimate_gas_cost(self, gas_price_gwei: float) -> float:
        """Estimate gas cost for a swap in USD."""
        # Typical swap uses ~150k gas
        gas_used = 150000
        eth_price = 2500  # Would get from context
        gas_cost_eth = (gas_price_gwei * gas_used) / 1e9
        return gas_cost_eth * eth_price
    
    async def execute(self, decision: AgentDecision) -> Tuple[bool, str]:
        """Execute an arbitrage trade."""
        if decision.decision_type != DecisionType.EXECUTE:
            return True, "No action required"
        
        self.status = AgentStatus.EXECUTING
        
        try:
            logger.info(
                f"Arbitrage Hunter executing: {decision.action} "
                f"for ${decision.amount:,.2f}"
            )
            
            # In production, this would:
            # 1. Check prices are still valid
            # 2. Calculate optimal trade size
            # 3. Execute atomic swap (possibly via flash loan)
            # 4. Verify profit
            
            # Record execution
            self.executed_arbs.append({
                "timestamp": datetime.utcnow(),
                "action": decision.action,
                "amount": decision.amount,
                "expected_profit": decision.expected_outcome,
            })
            
            self.last_execution = datetime.utcnow()
            self.status = AgentStatus.IDLE
            
            return True, f"Arbitrage executed: {decision.action}"
            
        except Exception as e:
            logger.error(f"Arbitrage execution failed: {e}")
            self.status = AgentStatus.ERROR
            return False, str(e)
    
    def scan_for_arbitrage(
        self,
        prices: Dict[str, Dict[str, float]],
        liquidity: Dict[str, Dict[str, float]],
        gas_price_gwei: float,
        eth_price_usd: float
    ) -> List[ArbitrageOpportunity]:
        """
        Scan for arbitrage opportunities across DEXes.
        
        Args:
            prices: {pair: {dex: price}}
            liquidity: {dex: {pool: tvl}}
            gas_price_gwei: Current gas price
            eth_price_usd: Current ETH price
        """
        opportunities = []
        
        for pair, dex_prices in prices.items():
            if len(dex_prices) < 2:
                continue
            
            # Find best buy and sell prices
            sorted_prices = sorted(dex_prices.items(), key=lambda x: x[1])
            buy_dex, buy_price = sorted_prices[0]
            sell_dex, sell_price = sorted_prices[-1]
            
            # Calculate profit
            profit_percent = (sell_price - buy_price) / buy_price
            
            if profit_percent < self.min_profit_threshold:
                continue
            
            # Estimate gas cost
            gas_cost_usd = self._estimate_gas_cost(gas_price_gwei)
            
            # Calculate max size based on liquidity
            buy_liquidity = liquidity.get(buy_dex, {}).get(pair, 0)
            sell_liquidity = liquidity.get(sell_dex, {}).get(pair, 0)
            max_size = min(buy_liquidity, sell_liquidity) * 0.1  # 10% of pool
            
            # Calculate profit
            gross_profit = max_size * profit_percent
            net_profit = gross_profit - gas_cost_usd
            
            if net_profit > 0:
                opportunities.append(ArbitrageOpportunity(
                    id=f"{pair}_{buy_dex}_{sell_dex}_{datetime.utcnow().timestamp()}",
                    token_in=pair.split("/")[0],
                    token_out=pair.split("/")[1],
                    buy_dex=buy_dex,
                    sell_dex=sell_dex,
                    buy_price=buy_price,
                    sell_price=sell_price,
                    profit_percent=profit_percent,
                    profit_usd=gross_profit,
                    max_size_usd=max_size,
                    gas_cost_usd=gas_cost_usd,
                    net_profit_usd=net_profit,
                    path=[buy_dex, sell_dex],
                    expires_at=datetime.utcnow(),
                    is_flash_loan=max_size > 10000,
                ))
        
        # Sort by net profit
        opportunities.sort(key=lambda x: x.net_profit_usd, reverse=True)
        
        return opportunities
