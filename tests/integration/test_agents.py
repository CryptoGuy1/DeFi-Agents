"""
Integration Tests for Multi-Agent DeFi Framework
================================================
Tests the agent system, orchestration, and decision-making.
"""

import pytest
import asyncio
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any

import sys
sys.path.insert(0, '../agents')

from crews.base_agent import (
    BaseAgent, MarketContext, AgentDecision, DecisionType, AgentStatus, AgentMemory
)
from crews.yield_optimizer import YieldOptimizerAgent
from crews.arbitrage_hunter import ArbitrageHunterAgent
from crews.risk_manager import RiskManagerAgent, RiskLevel, PortfolioRisk
from crews.orchestrator import AgentOrchestrator, OrchestratorStatus


# ============================================
# Fixtures
# ============================================

@pytest.fixture
def market_context() -> MarketContext:
    """Create a sample market context."""
    return MarketContext(
        timestamp=datetime.utcnow(),
        eth_price_usd=2500.0,
        gas_price_gwei=30.0,
        total_tvl_usd=50_000_000_000,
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


@pytest.fixture
def mock_llm_response():
    """Mock LLM response for testing."""
    return {
        "decision": "HOLD",
        "action": None,
        "target_protocol": None,
        "amount_usd": 0,
        "expected_outcome": "No action needed - current allocation is optimal",
        "reasoning": "Current APY is competitive and gas costs would offset benefits of switching",
        "confidence": 0.85,
        "risk_score": 20,
        "warnings": [],
    }


# ============================================
# Agent Memory Tests
# ============================================

class TestAgentMemory:
    """Tests for agent memory system."""
    
    def test_add_decision(self):
        """Test adding decisions to memory."""
        memory = AgentMemory("test_agent", max_history=5)
        
        for i in range(7):
            decision = AgentDecision(
                agent_id="test_agent",
                agent_type="test",
                decision_type=DecisionType.HOLD,
                action=None,
                target_protocol=None,
                amount=None,
                expected_outcome=f"Test outcome {i}",
                reasoning=f"Test reasoning {i}",
                confidence=0.8,
                risk_score=30,
                timestamp=datetime.utcnow(),
                context_hash="abc123",
            )
            memory.add_decision(decision)
        
        # Should only keep last 5
        assert len(memory.decisions) == 5
        assert "Test outcome 6" in memory.decisions[-1].expected_outcome
    
    def test_success_rate(self):
        """Test success rate calculation."""
        memory = AgentMemory("test_agent")
        
        # Add mix of decisions
        for decision_type in [DecisionType.EXECUTE, DecisionType.EXECUTE, DecisionType.HOLD, DecisionType.HOLD]:
            decision = AgentDecision(
                agent_id="test_agent",
                agent_type="test",
                decision_type=decision_type,
                action=None,
                target_protocol=None,
                amount=None,
                expected_outcome="Test",
                reasoning="Test",
                confidence=0.8,
                risk_score=30,
                timestamp=datetime.utcnow(),
                context_hash="abc123",
            )
            memory.add_decision(decision)
        
        # 2 EXECUTE out of 4
        assert memory.get_success_rate() == 0.5


# ============================================
# Yield Optimizer Tests
# ============================================

class TestYieldOptimizer:
    """Tests for yield optimizer agent."""
    
    @pytest.fixture
    def yield_agent(self):
        """Create yield optimizer agent."""
        with patch.object(YieldOptimizerAgent, '_init_llm'):
            agent = YieldOptimizerAgent("yield_test_001")
            agent.llm = AsyncMock()
            return agent
    
    @pytest.mark.asyncio
    async def test_analyze_with_llm(self, yield_agent, market_context, mock_llm_response):
        """Test yield analysis with mocked LLM."""
        import json
        
        # Mock LLM response
        mock_response = MagicMock()
        mock_response.content = json.dumps(mock_llm_response)
        yield_agent.llm.ainvoke = AsyncMock(return_value=mock_response)
        
        decision = await yield_agent.analyze(market_context)
        
        assert decision.agent_type == "yield_optimizer"
        assert decision.decision_type == DecisionType.HOLD
        assert decision.confidence == 0.85
        assert decision.risk_score == 20
    
    def test_format_opportunities(self, yield_agent):
        """Test opportunity formatting."""
        yield_data = {
            "aave": [
                {"name": "USDC Supply", "apy": 4.5, "tvl": 5_000_000, "risk": "low"},
            ],
        }
        
        formatted = yield_agent._format_opportunities(yield_data)
        
        assert "AAVE" in formatted
        assert "USDC Supply" in formatted
        assert "4.50%" in formatted
    
    def test_calculate_optimal_allocation(self, yield_agent):
        """Test allocation calculation."""
        from crews.yield_optimizer import YieldOpportunity
        
        opportunities = [
            YieldOpportunity(
                protocol="aave",
                asset="USDC",
                pool_address="0x...",
                apy=5.0,
                tvl=1_000_000,
                risk_score=30,
                type="lending",
                rewards=[],
                lockup_days=0,
            ),
            YieldOpportunity(
                protocol="compound",
                asset="USDC",
                pool_address="0x...",
                apy=4.5,
                tvl=500_000,
                risk_score=25,
                type="lending",
                rewards=[],
                lockup_days=0,
            ),
        ]
        
        allocations = yield_agent.calculate_optimal_allocation(
            opportunities,
            total_capital=100000,
            risk_budget=0.5,
        )
        
        assert len(allocations) > 0
        assert sum(allocations.values()) <= 100000


# ============================================
# Arbitrage Hunter Tests
# ============================================

class TestArbitrageHunter:
    """Tests for arbitrage hunter agent."""
    
    @pytest.fixture
    def arb_agent(self):
        """Create arbitrage hunter agent."""
        with patch.object(ArbitrageHunterAgent, '_init_llm'):
            agent = ArbitrageHunterAgent("arb_test_001")
            agent.llm = AsyncMock()
            return agent
    
    def test_scan_for_arbitrage(self, arb_agent):
        """Test arbitrage opportunity scanning."""
        prices = {
            "ETH/USDC": {
                "uniswap": 2500.00,
                "curve": 2505.00,  # 0.2% spread
                "balancer": 2502.00,
            },
        }
        
        liquidity = {
            "uniswap": {"ETH/USDC": 10_000_000},
            "curve": {"ETH/USDC": 8_000_000},
            "balancer": {"ETH/USDC": 5_000_000},
        }
        
        opportunities = arb_agent.scan_for_arbitrage(
            prices=prices,
            liquidity=liquidity,
            gas_price_gwei=30,
            eth_price_usd=2500,
        )
        
        # Should find opportunity between uniswap (low) and curve (high)
        if opportunities:
            opp = opportunities[0]
            assert opp.buy_dex == "uniswap"
            assert opp.sell_dex == "curve"
            assert opp.profit_percent > 0
    
    def test_gas_cost_estimation(self, arb_agent):
        """Test gas cost estimation."""
        cost = arb_agent._estimate_gas_cost(30)  # 30 gwei
        
        # Should be reasonable gas cost
        assert cost > 0
        assert cost < 100  # Less than $100 for a swap


# ============================================
# Risk Manager Tests
# ============================================

class TestRiskManager:
    """Tests for risk manager agent."""
    
    @pytest.fixture
    def risk_agent(self):
        """Create risk manager agent."""
        with patch.object(RiskManagerAgent, '_init_llm'):
            agent = RiskManagerAgent("risk_test_001")
            agent.llm = AsyncMock()
            return agent
    
    @pytest.mark.asyncio
    async def test_review_low_risk_decision(self, risk_agent):
        """Test approval of low-risk decision."""
        decision = AgentDecision(
            agent_id="yield_optimizer_001",
            agent_type="yield_optimizer",
            decision_type=DecisionType.EXECUTE,
            action="Deposit USDC to Aave",
            target_protocol="aave",
            amount=10000,
            expected_outcome="Expected 4.5% APY",
            reasoning="Higher yield with acceptable risk",
            confidence=0.85,
            risk_score=25,
            timestamp=datetime.utcnow(),
            context_hash="abc123",
        )
        
        assessment = await risk_agent.review_decision(decision)
        
        assert assessment.approved
        assert assessment.risk_level == RiskLevel.LOW
        assert assessment.veto_reason is None
    
    @pytest.mark.asyncio
    async def test_veto_high_risk_decision(self, risk_agent):
        """Test veto of high-risk decision."""
        decision = AgentDecision(
            agent_id="arb_hunter_001",
            agent_type="arbitrage_hunter",
            decision_type=DecisionType.EXECUTE,
            action="Flash loan arbitrage",
            target_protocol="unknown_protocol",
            amount=500000,
            expected_outcome="Expected 0.5% profit",
            reasoning="Large flash loan opportunity",
            confidence=0.3,  # Low confidence
            risk_score=90,   # High risk
            timestamp=datetime.utcnow(),
            context_hash="abc123",
        )
        
        assessment = await risk_agent.review_decision(decision)
        
        assert not assessment.approved
        assert assessment.risk_level == RiskLevel.CRITICAL
        assert assessment.veto_reason is not None
    
    def test_calculate_portfolio_risk(self, risk_agent):
        """Test portfolio risk calculation."""
        positions = {
            "aave_usdc": 50000,
            "compound_usdc": 30000,
            "curve_3pool": 20000,
        }
        
        price_history = {
            "ETH": [2400, 2450, 2500, 2480, 2520],
            "BTC": [42000, 42500, 43000, 42800, 43200],
        }
        
        health_factors = {
            "aave": 2.1,
            "compound": 1.8,
        }
        
        risk = risk_agent.calculate_portfolio_risk(
            positions=positions,
            price_history=price_history,
            health_factors=health_factors,
        )
        
        assert risk.total_value_usd == 100000
        assert risk.concentration_risk > 0
        assert risk.liquidation_risk < 0.5  # Should be low with good health factors
        assert 0 <= risk.overall_risk_score <= 100
    
    @pytest.mark.asyncio
    async def test_emergency_shutdown(self, risk_agent):
        """Test emergency shutdown functionality."""
        # Register mock agents
        mock_agent1 = MagicMock()
        mock_agent1.agent_id = "mock_agent_1"
        mock_agent2 = MagicMock()
        mock_agent2.agent_id = "mock_agent_2"
        
        risk_agent.register_agent(mock_agent1)
        risk_agent.register_agent(mock_agent2)
        
        result = await risk_agent.emergency_shutdown("Test emergency")
        
        assert result
        mock_agent1.pause.assert_called_once()
        mock_agent2.pause.assert_called_once()


# ============================================
# Orchestrator Tests
# ============================================

class TestOrchestrator:
    """Tests for agent orchestrator."""
    
    @pytest.fixture
    def orchestrator(self):
        """Create orchestrator."""
        orch = AgentOrchestrator()
        return orch
    
    def test_initialization(self, orchestrator):
        """Test orchestrator initialization."""
        assert orchestrator.status == OrchestratorStatus.IDLE
        assert len(orchestrator.agents) == 0
    
    def test_initialize_agents(self, orchestrator):
        """Test agent initialization."""
        with patch.object(YieldOptimizerAgent, '_init_llm'):
            with patch.object(ArbitrageHunterAgent, '_init_llm'):
                with patch.object(RiskManagerAgent, '_init_llm'):
                    orchestrator.initialize_agents()
        
        assert len(orchestrator.agents) == 3
        assert "risk_manager_001" in orchestrator.agents
        assert "yield_optimizer_001" in orchestrator.agents
        assert "arbitrage_hunter_001" in orchestrator.agents
    
    def test_pause_resume(self, orchestrator):
        """Test pause and resume functionality."""
        orchestrator.status = OrchestratorStatus.RUNNING
        
        orchestrator.pause()
        assert orchestrator.status == OrchestratorStatus.PAUSED
        
        orchestrator.resume()
        assert orchestrator.status == OrchestratorStatus.RUNNING
    
    def test_get_state(self, orchestrator):
        """Test state retrieval."""
        orchestrator.cycle_count = 10
        
        state = orchestrator.get_state()
        
        assert state.cycle_count == 10
        assert state.status == OrchestratorStatus.IDLE
    
    def test_pending_approvals(self, orchestrator):
        """Test pending approval management."""
        decision = AgentDecision(
            agent_id="test_agent",
            agent_type="test",
            decision_type=DecisionType.QUEUE_FOR_APPROVAL,
            action="Large trade",
            target_protocol="aave",
            amount=100000,
            expected_outcome="High value trade",
            reasoning="Requires approval",
            confidence=0.9,
            risk_score=40,
            timestamp=datetime.utcnow(),
            context_hash="abc123",
            requires_approval=True,
        )
        
        orchestrator.pending_approvals.append(decision)
        
        approvals = orchestrator.get_pending_approvals()
        
        assert len(approvals) == 1
        assert approvals[0]["agent_id"] == "test_agent"
        assert approvals[0]["amount"] == 100000


# ============================================
# Decision Flow Tests
# ============================================

class TestDecisionFlow:
    """Tests for complete decision flow."""
    
    @pytest.mark.asyncio
    async def test_full_decision_flow(self, market_context):
        """Test complete flow from analysis to execution."""
        with patch.object(YieldOptimizerAgent, '_init_llm'):
            with patch.object(RiskManagerAgent, '_init_llm'):
                # Create agents
                yield_agent = YieldOptimizerAgent("yield_test")
                risk_agent = RiskManagerAgent("risk_test")
                
                # Mock LLM responses
                import json
                
                yield_response = MagicMock()
                yield_response.content = json.dumps({
                    "decision": "EXECUTE",
                    "action": "Deposit to Aave",
                    "target_protocol": "aave",
                    "amount_usd": 10000,
                    "expected_outcome": "4.5% APY",
                    "reasoning": "Better yield",
                    "confidence": 0.85,
                    "risk_score": 25,
                    "warnings": [],
                })
                
                yield_agent.llm = AsyncMock()
                yield_agent.llm.ainvoke = AsyncMock(return_value=yield_response)
                
                risk_agent.llm = AsyncMock()
                
                # Register agent with risk manager
                risk_agent.register_agent(yield_agent)
                
                # Get decision from yield agent
                decision = await yield_agent.analyze(market_context)
                
                assert decision.decision_type == DecisionType.EXECUTE
                
                # Review with risk manager
                assessment = await risk_agent.review_decision(decision)
                
                assert assessment.approved
                
                # Execute if approved
                if assessment.approved:
                    success, result = await yield_agent.execute(decision)
                    assert success


# ============================================
# Run Tests
# ============================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
