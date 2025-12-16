"""
Backtesting Engine
==================
Historical simulation framework for DeFi agent strategies.
"""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any
from decimal import Decimal
from enum import Enum
import json
from loguru import logger

from ..crews.base_agent import MarketContext, AgentDecision, DecisionType


class BacktestStatus(str, Enum):
    """Backtest status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Trade:
    """Represents a simulated trade."""
    timestamp: datetime
    agent_id: str
    action: str
    protocol: str
    asset_in: str
    asset_out: str
    amount_in: Decimal
    amount_out: Decimal
    price: float
    gas_cost_usd: float
    slippage: float
    pnl: float = 0.0
    
    def to_dict(self) -> Dict:
        return {
            "timestamp": self.timestamp.isoformat(),
            "agent_id": self.agent_id,
            "action": self.action,
            "protocol": self.protocol,
            "asset_in": self.asset_in,
            "asset_out": self.asset_out,
            "amount_in": float(self.amount_in),
            "amount_out": float(self.amount_out),
            "price": self.price,
            "gas_cost_usd": self.gas_cost_usd,
            "slippage": self.slippage,
            "pnl": self.pnl,
        }


@dataclass
class PortfolioState:
    """Portfolio state at a point in time."""
    timestamp: datetime
    total_value_usd: float
    positions: Dict[str, float]
    cash: float
    pnl: float
    drawdown: float
    
    def to_dict(self) -> Dict:
        return {
            "timestamp": self.timestamp.isoformat(),
            "total_value_usd": self.total_value_usd,
            "positions": self.positions,
            "cash": self.cash,
            "pnl": self.pnl,
            "drawdown": self.drawdown,
        }


@dataclass
class BacktestConfig:
    """Backtest configuration."""
    start_date: datetime
    end_date: datetime
    initial_capital: float
    
    # Strategy settings
    agents_enabled: List[str] = field(default_factory=lambda: [
        "yield_optimizer",
        "arbitrage_hunter",
        "rebalancer",
    ])
    
    # Risk parameters
    max_single_trade_percent: float = 10.0
    max_protocol_exposure_percent: float = 25.0
    max_drawdown_percent: float = 15.0
    
    # Execution settings
    execution_interval_minutes: int = 60
    slippage_model: str = "linear"  # linear, sqrt, constant
    base_slippage_bps: float = 10.0  # 0.1%
    gas_price_gwei: float = 30.0
    
    # Data settings
    price_data_source: str = "mock"  # mock, csv, api
    data_file_path: Optional[str] = None


@dataclass
class BacktestResult:
    """Complete backtest results."""
    config: BacktestConfig
    status: BacktestStatus
    
    # Performance metrics
    total_return: float = 0.0
    annualized_return: float = 0.0
    sharpe_ratio: float = 0.0
    sortino_ratio: float = 0.0
    max_drawdown: float = 0.0
    win_rate: float = 0.0
    profit_factor: float = 0.0
    
    # Trade statistics
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    avg_trade_pnl: float = 0.0
    avg_holding_time_hours: float = 0.0
    
    # Time series
    equity_curve: List[PortfolioState] = field(default_factory=list)
    trades: List[Trade] = field(default_factory=list)
    
    # Agent performance
    agent_stats: Dict[str, Dict] = field(default_factory=dict)
    
    # Execution info
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    error_message: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return {
            "status": self.status.value,
            "total_return": self.total_return,
            "annualized_return": self.annualized_return,
            "sharpe_ratio": self.sharpe_ratio,
            "sortino_ratio": self.sortino_ratio,
            "max_drawdown": self.max_drawdown,
            "win_rate": self.win_rate,
            "profit_factor": self.profit_factor,
            "total_trades": self.total_trades,
            "winning_trades": self.winning_trades,
            "losing_trades": self.losing_trades,
            "avg_trade_pnl": self.avg_trade_pnl,
            "equity_curve": [s.to_dict() for s in self.equity_curve[-100:]],
            "trades": [t.to_dict() for t in self.trades[-50:]],
            "agent_stats": self.agent_stats,
        }


class MockDataProvider:
    """Provides mock historical data for backtesting."""
    
    def __init__(self, start_date: datetime, end_date: datetime):
        self.start_date = start_date
        self.end_date = end_date
        self.current_date = start_date
        
        # Base prices
        self.base_prices = {
            "ETH": 2500.0,
            "BTC": 45000.0,
            "USDC": 1.0,
            "DAI": 1.0,
            "USDT": 1.0,
        }
        
        # Volatility
        self.volatility = {
            "ETH": 0.03,
            "BTC": 0.025,
            "USDC": 0.0001,
            "DAI": 0.0005,
            "USDT": 0.0002,
        }
        
        # Protocol yields (base APY)
        self.base_yields = {
            "aave_usdc": 4.5,
            "aave_eth": 2.0,
            "compound_usdc": 4.2,
            "curve_3pool": 3.0,
            "uniswap_eth_usdc": 15.0,
        }
    
    def get_prices(self, timestamp: datetime) -> Dict[str, float]:
        """Generate prices for a timestamp."""
        import random
        random.seed(int(timestamp.timestamp()))
        
        prices = {}
        for asset, base_price in self.base_prices.items():
            vol = self.volatility.get(asset, 0.02)
            change = random.gauss(0, vol)
            
            # Add some trend
            days_elapsed = (timestamp - self.start_date).days
            trend = 0.0001 * days_elapsed  # Slight upward trend
            
            prices[asset] = base_price * (1 + change + trend)
        
        return prices
    
    def get_yields(self, timestamp: datetime) -> Dict[str, float]:
        """Generate protocol yields for a timestamp."""
        import random
        random.seed(int(timestamp.timestamp()) + 1000)
        
        yields = {}
        for protocol, base_yield in self.base_yields.items():
            # Add some variation
            change = random.gauss(0, 0.5)
            yields[protocol] = max(0.1, base_yield + change)
        
        return yields
    
    def get_gas_price(self, timestamp: datetime) -> float:
        """Generate gas price for a timestamp."""
        import random
        random.seed(int(timestamp.timestamp()) + 2000)
        
        # Base gas with variation
        base_gas = 30.0
        hour = timestamp.hour
        
        # Higher gas during US business hours
        if 13 <= hour <= 21:
            base_gas *= 1.5
        
        return base_gas * random.uniform(0.8, 1.5)
    
    def get_market_context(self, timestamp: datetime) -> MarketContext:
        """Generate complete market context."""
        prices = self.get_prices(timestamp)
        yields = self.get_yields(timestamp)
        gas_price = self.get_gas_price(timestamp)
        
        return MarketContext(
            timestamp=timestamp,
            eth_price_usd=prices.get("ETH", 2500.0),
            gas_price_gwei=gas_price,
            total_tvl_usd=50_000_000_000,
            market_sentiment="neutral",
            volatility_index=0.5,
            protocol_data={
                "prices": prices,
                "yields": yields,
                "portfolio": {},
            },
        )


class BacktestEngine:
    """
    Backtesting engine for DeFi agent strategies.
    
    Simulates agent behavior on historical data to evaluate
    strategy performance before live deployment.
    """
    
    def __init__(self, config: BacktestConfig):
        self.config = config
        self.result = BacktestResult(config=config, status=BacktestStatus.PENDING)
        
        # Portfolio state
        self.cash = config.initial_capital
        self.positions: Dict[str, float] = {}
        self.high_water_mark = config.initial_capital
        
        # Data provider
        self.data_provider = MockDataProvider(
            config.start_date,
            config.end_date
        )
        
        # Agents (mock versions for backtesting)
        self.agents: Dict[str, Any] = {}
        
        # Callbacks
        self.on_trade: Optional[Callable] = None
        self.on_step: Optional[Callable] = None
    
    async def run(self) -> BacktestResult:
        """Run the backtest simulation."""
        self.result.status = BacktestStatus.RUNNING
        self.result.start_time = datetime.utcnow()
        
        logger.info(f"Starting backtest: {self.config.start_date} to {self.config.end_date}")
        
        try:
            # Initialize agents
            await self._initialize_agents()
            
            # Main simulation loop
            current_time = self.config.start_date
            step_delta = timedelta(minutes=self.config.execution_interval_minutes)
            
            while current_time <= self.config.end_date:
                await self._simulation_step(current_time)
                current_time += step_delta
            
            # Calculate final metrics
            self._calculate_metrics()
            
            self.result.status = BacktestStatus.COMPLETED
            logger.info(f"Backtest completed. Total return: {self.result.total_return:.2f}%")
            
        except Exception as e:
            logger.error(f"Backtest failed: {e}")
            self.result.status = BacktestStatus.FAILED
            self.result.error_message = str(e)
        
        self.result.end_time = datetime.utcnow()
        return self.result
    
    async def _initialize_agents(self):
        """Initialize mock agents for backtesting."""
        for agent_type in self.config.agents_enabled:
            self.agents[agent_type] = MockAgent(agent_type)
    
    async def _simulation_step(self, timestamp: datetime):
        """Execute one simulation step."""
        # Get market context
        context = self.data_provider.get_market_context(timestamp)
        
        # Update portfolio with current prices
        portfolio_value = self._calculate_portfolio_value(context)
        
        # Run each agent
        for agent_id, agent in self.agents.items():
            decision = await agent.analyze(context)
            
            if decision.decision_type == DecisionType.EXECUTE:
                trade = await self._execute_trade(decision, context, timestamp)
                if trade:
                    self.result.trades.append(trade)
                    
                    if self.on_trade:
                        self.on_trade(trade)
        
        # Record portfolio state
        portfolio_value = self._calculate_portfolio_value(context)
        pnl = (portfolio_value - self.config.initial_capital) / self.config.initial_capital * 100
        
        # Update high water mark and drawdown
        if portfolio_value > self.high_water_mark:
            self.high_water_mark = portfolio_value
        
        drawdown = (self.high_water_mark - portfolio_value) / self.high_water_mark * 100
        
        state = PortfolioState(
            timestamp=timestamp,
            total_value_usd=portfolio_value,
            positions=self.positions.copy(),
            cash=self.cash,
            pnl=pnl,
            drawdown=drawdown,
        )
        
        self.result.equity_curve.append(state)
        
        if self.on_step:
            self.on_step(state)
    
    async def _execute_trade(
        self,
        decision: AgentDecision,
        context: MarketContext,
        timestamp: datetime
    ) -> Optional[Trade]:
        """Execute a simulated trade."""
        if not decision.action or decision.amount is None:
            return None
        
        amount = float(decision.amount)
        
        # Check trade size limits
        portfolio_value = self._calculate_portfolio_value(context)
        max_trade = portfolio_value * (self.config.max_single_trade_percent / 100)
        
        if amount > max_trade:
            amount = max_trade
        
        # Calculate slippage
        slippage = self._calculate_slippage(amount)
        
        # Calculate gas cost
        gas_cost = context.gas_price_gwei * 200000 / 1e9 * context.eth_price_usd
        
        # Simulate trade execution
        # This is simplified - real implementation would track specific assets
        
        trade = Trade(
            timestamp=timestamp,
            agent_id=decision.agent_id,
            action=decision.action,
            protocol=decision.target_protocol or "unknown",
            asset_in="USDC",
            asset_out="USDC",
            amount_in=Decimal(str(amount)),
            amount_out=Decimal(str(amount * (1 - slippage))),
            price=1.0,
            gas_cost_usd=gas_cost,
            slippage=slippage,
            pnl=0.0,  # Calculate later
        )
        
        # Update positions
        self.cash -= gas_cost
        
        return trade
    
    def _calculate_slippage(self, amount: float) -> float:
        """Calculate slippage based on trade size."""
        base_slippage = self.config.base_slippage_bps / 10000
        
        if self.config.slippage_model == "constant":
            return base_slippage
        elif self.config.slippage_model == "sqrt":
            # Slippage increases with square root of size
            return base_slippage * (1 + (amount / 100000) ** 0.5)
        else:  # linear
            # Slippage increases linearly with size
            return base_slippage * (1 + amount / 1000000)
    
    def _calculate_portfolio_value(self, context: MarketContext) -> float:
        """Calculate total portfolio value."""
        prices = context.protocol_data.get("prices", {})
        
        total = self.cash
        for asset, amount in self.positions.items():
            price = prices.get(asset, 1.0)
            total += amount * price
        
        return total
    
    def _calculate_metrics(self):
        """Calculate performance metrics from results."""
        if not self.result.equity_curve:
            return
        
        # Basic metrics
        initial_value = self.config.initial_capital
        final_value = self.result.equity_curve[-1].total_value_usd
        
        self.result.total_return = (final_value - initial_value) / initial_value * 100
        
        # Annualized return
        days = (self.config.end_date - self.config.start_date).days
        if days > 0:
            self.result.annualized_return = (
                (1 + self.result.total_return / 100) ** (365 / days) - 1
            ) * 100
        
        # Max drawdown
        self.result.max_drawdown = max(s.drawdown for s in self.result.equity_curve)
        
        # Trade statistics
        self.result.total_trades = len(self.result.trades)
        
        if self.result.trades:
            winning = [t for t in self.result.trades if t.pnl > 0]
            losing = [t for t in self.result.trades if t.pnl < 0]
            
            self.result.winning_trades = len(winning)
            self.result.losing_trades = len(losing)
            
            if self.result.total_trades > 0:
                self.result.win_rate = len(winning) / self.result.total_trades * 100
                self.result.avg_trade_pnl = sum(t.pnl for t in self.result.trades) / self.result.total_trades
            
            # Profit factor
            gross_profit = sum(t.pnl for t in winning) if winning else 0
            gross_loss = abs(sum(t.pnl for t in losing)) if losing else 0
            
            if gross_loss > 0:
                self.result.profit_factor = gross_profit / gross_loss
        
        # Sharpe ratio (simplified)
        returns = []
        for i in range(1, len(self.result.equity_curve)):
            prev = self.result.equity_curve[i-1].total_value_usd
            curr = self.result.equity_curve[i].total_value_usd
            returns.append((curr - prev) / prev)
        
        if returns:
            import statistics
            avg_return = statistics.mean(returns)
            std_return = statistics.stdev(returns) if len(returns) > 1 else 0.01
            
            if std_return > 0:
                # Annualize: assume hourly returns
                self.result.sharpe_ratio = (avg_return * 8760) / (std_return * (8760 ** 0.5))
            
            # Sortino ratio (only downside deviation)
            negative_returns = [r for r in returns if r < 0]
            if negative_returns:
                downside_std = statistics.stdev(negative_returns)
                if downside_std > 0:
                    self.result.sortino_ratio = (avg_return * 8760) / (downside_std * (8760 ** 0.5))
        
        # Agent statistics
        for agent_id in self.agents:
            agent_trades = [t for t in self.result.trades if t.agent_id == agent_id]
            self.result.agent_stats[agent_id] = {
                "trades": len(agent_trades),
                "total_pnl": sum(t.pnl for t in agent_trades),
                "win_rate": len([t for t in agent_trades if t.pnl > 0]) / len(agent_trades) * 100 if agent_trades else 0,
            }


class MockAgent:
    """Mock agent for backtesting."""
    
    def __init__(self, agent_type: str):
        self.agent_id = f"{agent_type}_backtest"
        self.agent_type = agent_type
    
    async def analyze(self, context: MarketContext) -> AgentDecision:
        """Generate mock decisions based on simple rules."""
        import random
        
        # Simple random decision for demo
        # In real backtest, would use actual agent logic
        
        decision_type = DecisionType.HOLD
        action = None
        amount = None
        
        if random.random() < 0.1:  # 10% chance of action
            if self.agent_type == "yield_optimizer":
                decision_type = DecisionType.EXECUTE
                action = "Reallocate to higher yield"
                amount = random.uniform(1000, 10000)
            elif self.agent_type == "arbitrage_hunter":
                if random.random() < 0.5:
                    decision_type = DecisionType.EXECUTE
                    action = "Arbitrage opportunity"
                    amount = random.uniform(500, 5000)
        
        return AgentDecision(
            agent_id=self.agent_id,
            agent_type=self.agent_type,
            decision_type=decision_type,
            action=action,
            target_protocol="aave",
            amount=Decimal(str(amount)) if amount else None,
            expected_outcome="Simulated outcome",
            reasoning="Backtest simulation",
            confidence=0.8,
            risk_score=30,
            timestamp=context.timestamp,
            context_hash="",
        )
