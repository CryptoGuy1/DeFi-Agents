"""
Gas Optimizer Agent
===================
Optimizes transaction timing and batching for gas efficiency.
"""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from decimal import Decimal
from collections import deque

from .base_agent import (
    BaseAgent,
    MarketContext,
    AgentDecision,
    DecisionType,
)


@dataclass
class PendingTransaction:
    """A transaction waiting for optimal gas conditions."""
    id: str
    action: str
    target_protocol: str
    calldata: bytes
    estimated_gas: int
    max_gas_price_gwei: float
    deadline: datetime
    priority: str  # "critical", "high", "medium", "low"
    value_usd: float
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class GasCondition:
    """Current gas market conditions."""
    current_gwei: float
    avg_1h_gwei: float
    avg_24h_gwei: float
    percentile_25: float  # 25th percentile (cheap)
    percentile_75: float  # 75th percentile (expensive)
    predicted_1h: float
    is_congested: bool
    optimal_time_estimate: Optional[str]


class GasOptimizerAgent(BaseAgent):
    """
    Agent that optimizes gas costs across all transactions.
    
    Responsibilities:
    - Monitor gas prices and predict optimal execution times
    - Queue non-urgent transactions for better gas prices
    - Batch multiple transactions when beneficial
    - Execute transactions at optimal gas prices
    """
    
    def __init__(self, agent_id: str):
        super().__init__(agent_id, "gas_optimizer")
        
        # Transaction queue
        self.pending_transactions: deque = deque(maxlen=100)
        
        # Gas thresholds (in gwei)
        self.low_gas_threshold = 20
        self.medium_gas_threshold = 50
        self.high_gas_threshold = 100
        self.emergency_gas_threshold = 200
        
        # Timing preferences
        self.max_wait_hours = {
            "critical": 0.5,   # 30 minutes
            "high": 4,        # 4 hours
            "medium": 24,     # 24 hours
            "low": 72,        # 72 hours
        }
        
        # Gas history for prediction
        self.gas_history: deque = deque(maxlen=1440)  # 24 hours of minute data
        
    def _build_system_prompt(self) -> str:
        return f"""You are a Gas Optimizer AI agent for a DeFi portfolio.

Your role is to:
1. Monitor Ethereum gas prices continuously
2. Predict optimal execution windows
3. Queue and batch transactions for efficiency
4. Execute transactions at favorable gas prices

Gas Thresholds:
- Low (Optimal): < {self.low_gas_threshold} gwei
- Medium: {self.low_gas_threshold}-{self.medium_gas_threshold} gwei
- High: {self.medium_gas_threshold}-{self.high_gas_threshold} gwei
- Very High: > {self.high_gas_threshold} gwei

Maximum Wait Times by Priority:
- Critical: {self.max_wait_hours['critical']} hours
- High: {self.max_wait_hours['high']} hours
- Medium: {self.max_wait_hours['medium']} hours
- Low: {self.max_wait_hours['low']} hours

You MUST respond with a JSON object containing:
{{
    "decision": "EXECUTE" | "HOLD" | "ALERT",
    "action": "execute_now" | "queue" | "batch_execute" | null,
    "transactions_to_execute": [transaction_ids],
    "batch_savings_usd": number,
    "expected_outcome": string,
    "reasoning": string,
    "confidence": 0.0-1.0,
    "risk_score": 0-100,
    "optimal_gas_price": number,
    "warnings": []
}}

Prioritize cost savings but never let critical transactions expire."""

    def _build_analysis_prompt(self, context: MarketContext) -> str:
        gas_conditions = self._analyze_gas_conditions(context)
        pending_txs = self._format_pending_transactions()
        prediction = self._predict_gas_trend()
        
        return f"""Analyze gas conditions and pending transactions:

CURRENT GAS CONDITIONS:
- Current Gas Price: {context.gas_price_gwei:.1f} gwei
- 1-Hour Average: {gas_conditions.avg_1h_gwei:.1f} gwei
- 24-Hour Average: {gas_conditions.avg_24h_gwei:.1f} gwei
- 25th Percentile: {gas_conditions.percentile_25:.1f} gwei
- 75th Percentile: {gas_conditions.percentile_75:.1f} gwei
- Network Status: {'🔴 Congested' if gas_conditions.is_congested else '🟢 Normal'}

GAS PREDICTION (Next 1-4 hours):
{prediction}

PENDING TRANSACTIONS:
{pending_txs}

ETH PRICE: ${context.eth_price_usd:,.2f}

Evaluate:
1. Should any pending transactions execute now?
2. Can transactions be batched for savings?
3. What is the optimal gas price to set?
4. Are any transactions at risk of deadline expiry?"""

    def _analyze_gas_conditions(self, context: MarketContext) -> GasCondition:
        """Analyze current gas market conditions."""
        current_gas = context.gas_price_gwei
        
        # Calculate averages from history
        if self.gas_history:
            history_list = list(self.gas_history)
            avg_1h = sum(history_list[-60:]) / min(60, len(history_list))
            avg_24h = sum(history_list) / len(history_list)
            sorted_history = sorted(history_list)
            p25 = sorted_history[len(sorted_history) // 4]
            p75 = sorted_history[3 * len(sorted_history) // 4]
        else:
            avg_1h = current_gas
            avg_24h = current_gas
            p25 = current_gas * 0.8
            p75 = current_gas * 1.2
        
        # Record current gas
        self.gas_history.append(current_gas)
        
        return GasCondition(
            current_gwei=current_gas,
            avg_1h_gwei=avg_1h,
            avg_24h_gwei=avg_24h,
            percentile_25=p25,
            percentile_75=p75,
            predicted_1h=self._simple_prediction(),
            is_congested=current_gas > self.high_gas_threshold,
            optimal_time_estimate=self._estimate_optimal_time(current_gas, p25),
        )

    def _simple_prediction(self) -> float:
        """Simple gas prediction based on recent trend."""
        if len(self.gas_history) < 10:
            return list(self.gas_history)[-1] if self.gas_history else 30.0
        
        recent = list(self.gas_history)[-10:]
        trend = (recent[-1] - recent[0]) / 10
        
        # Predict 1 hour ahead with dampening
        prediction = recent[-1] + (trend * 60 * 0.5)
        return max(10, prediction)

    def _estimate_optimal_time(self, current: float, target: float) -> Optional[str]:
        """Estimate when gas might reach target level."""
        if current <= target:
            return "Now"
        
        # Analyze historical patterns for typical low-gas periods
        # In production, would use ML model or historical data
        
        hour = datetime.utcnow().hour
        
        # Typically lowest gas: early morning UTC
        if hour >= 20 or hour < 6:
            return "Currently in low-gas window"
        elif hour < 12:
            return "~4-8 hours (early morning UTC)"
        else:
            return "~8-12 hours (overnight UTC)"

    def _format_pending_transactions(self) -> str:
        """Format pending transactions for display."""
        if not self.pending_transactions:
            return "No pending transactions"
        
        lines = []
        for tx in self.pending_transactions:
            time_remaining = tx.deadline - datetime.utcnow()
            hours_remaining = time_remaining.total_seconds() / 3600
            
            status = "⚠️" if hours_remaining < 1 else "🟢"
            
            lines.append(
                f"{status} [{tx.priority.upper()}] {tx.action} "
                f"(${tx.value_usd:,.2f}) - "
                f"{hours_remaining:.1f}h remaining, "
                f"max {tx.max_gas_price_gwei:.0f} gwei"
            )
        
        return "\n".join(lines)

    def _predict_gas_trend(self) -> str:
        """Generate gas trend prediction."""
        if len(self.gas_history) < 60:
            return "Insufficient data for prediction"
        
        recent = list(self.gas_history)[-60:]
        current = recent[-1]
        avg = sum(recent) / len(recent)
        
        if current < avg * 0.8:
            return "📉 Gas currently BELOW average - good time to execute"
        elif current > avg * 1.2:
            return "📈 Gas currently ABOVE average - consider waiting"
        else:
            return "➡️ Gas at normal levels"

    async def execute(self, decision: AgentDecision) -> Tuple[bool, Dict]:
        """Execute the gas optimization decision."""
        if decision.decision_type != DecisionType.EXECUTE:
            return True, {"message": "Waiting for better gas conditions"}
        
        try:
            action = decision.action
            
            if action == "execute_now":
                return await self._execute_transactions(decision)
            elif action == "batch_execute":
                return await self._batch_execute(decision)
            else:
                return True, {"message": "No action needed"}
                
        except Exception as e:
            self.logger.error(f"Gas optimizer execution failed: {e}")
            return False, {"error": str(e)}

    async def _execute_transactions(self, decision: AgentDecision) -> Tuple[bool, Dict]:
        """Execute pending transactions."""
        executed = []
        failed = []
        
        for tx in list(self.pending_transactions):
            if self._should_execute(tx, decision):
                try:
                    result = await self._send_transaction(tx)
                    executed.append({"id": tx.id, "result": result})
                    self.pending_transactions.remove(tx)
                except Exception as e:
                    failed.append({"id": tx.id, "error": str(e)})
        
        return True, {
            "executed": len(executed),
            "failed": len(failed),
            "details": executed,
        }

    async def _batch_execute(self, decision: AgentDecision) -> Tuple[bool, Dict]:
        """Batch multiple transactions together."""
        self.logger.info("Batching transactions for gas efficiency")
        
        # Group compatible transactions
        batches = self._group_transactions()
        
        results = []
        for batch in batches:
            result = await self._execute_batch(batch)
            results.append(result)
        
        return True, {"batches_executed": len(results), "results": results}

    def _should_execute(self, tx: PendingTransaction, decision: AgentDecision) -> bool:
        """Check if a transaction should be executed now."""
        # Check deadline
        if datetime.utcnow() >= tx.deadline:
            return True  # Must execute before expiry
        
        # Check gas price
        if hasattr(decision, 'context_hash') and decision.context_hash:
            optimal_gas = decision.context_hash.get('optimal_gas_price', 100)
            if optimal_gas <= tx.max_gas_price_gwei:
                return True
        
        return False

    def _group_transactions(self) -> List[List[PendingTransaction]]:
        """Group transactions that can be batched together."""
        # Group by target protocol
        groups: Dict[str, List[PendingTransaction]] = {}
        
        for tx in self.pending_transactions:
            key = tx.target_protocol
            if key not in groups:
                groups[key] = []
            groups[key].append(tx)
        
        return list(groups.values())

    async def _send_transaction(self, tx: PendingTransaction) -> Dict:
        """Send a single transaction."""
        self.logger.info(f"Sending transaction: {tx.action}")
        
        # In production: Send via web3
        return {
            "tx_hash": "0x...",
            "gas_used": tx.estimated_gas,
            "status": "success",
        }

    async def _execute_batch(self, batch: List[PendingTransaction]) -> Dict:
        """Execute a batch of transactions."""
        self.logger.info(f"Executing batch of {len(batch)} transactions")
        
        # In production: Use multicall or bundler
        return {
            "batch_size": len(batch),
            "total_gas_saved": sum(tx.estimated_gas for tx in batch) * 0.2,
            "status": "success",
        }

    def queue_transaction(
        self,
        action: str,
        target_protocol: str,
        calldata: bytes,
        estimated_gas: int,
        max_gas_price_gwei: float,
        priority: str = "medium",
        value_usd: float = 0,
        max_wait_hours: Optional[float] = None,
    ) -> str:
        """Add a transaction to the optimization queue."""
        tx_id = f"tx_{datetime.utcnow().timestamp()}"
        
        wait_hours = max_wait_hours or self.max_wait_hours.get(priority, 24)
        deadline = datetime.utcnow() + timedelta(hours=wait_hours)
        
        tx = PendingTransaction(
            id=tx_id,
            action=action,
            target_protocol=target_protocol,
            calldata=calldata,
            estimated_gas=estimated_gas,
            max_gas_price_gwei=max_gas_price_gwei,
            deadline=deadline,
            priority=priority,
            value_usd=value_usd,
        )
        
        self.pending_transactions.append(tx)
        self.logger.info(f"Queued transaction {tx_id}: {action}")
        
        return tx_id

    def get_pending_count(self) -> int:
        """Get number of pending transactions."""
        return len(self.pending_transactions)

    def estimate_savings(self, current_gas: float, target_gas: float) -> float:
        """Estimate USD savings from waiting for better gas."""
        if not self.pending_transactions:
            return 0
        
        total_gas = sum(tx.estimated_gas for tx in self.pending_transactions)
        gas_saved = (current_gas - target_gas) * total_gas
        
        # Convert to USD (rough estimate at $2500 ETH)
        eth_saved = gas_saved / 1e9
        usd_saved = eth_saved * 2500
        
        return usd_saved

    def get_queue_status(self) -> Dict:
        """Get status of the transaction queue."""
        if not self.pending_transactions:
            return {"pending": 0, "by_priority": {}}
        
        by_priority = {}
        for tx in self.pending_transactions:
            if tx.priority not in by_priority:
                by_priority[tx.priority] = 0
            by_priority[tx.priority] += 1
        
        return {
            "pending": len(self.pending_transactions),
            "by_priority": by_priority,
            "total_value_usd": sum(tx.value_usd for tx in self.pending_transactions),
            "oldest_deadline": min(tx.deadline for tx in self.pending_transactions).isoformat(),
        }
