"""
Database Models for DeFi Agents Framework
==========================================
SQLAlchemy models for persisting agent state, decisions, and analytics.
"""

from datetime import datetime
from typing import Optional, List
from enum import Enum as PyEnum
from decimal import Decimal

from sqlalchemy import (
    Column, Integer, String, DateTime, Boolean, Float, Text,
    ForeignKey, Enum, Numeric, JSON, Index, UniqueConstraint
)
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid

Base = declarative_base()


# ============================================
# Enums
# ============================================

class AgentType(PyEnum):
    YIELD_OPTIMIZER = "yield_optimizer"
    ARBITRAGE_HUNTER = "arbitrage_hunter"
    LIQUIDATION_PROTECTOR = "liquidation_protector"
    REBALANCER = "rebalancer"
    GAS_OPTIMIZER = "gas_optimizer"
    RISK_MANAGER = "risk_manager"


class AgentStatus(PyEnum):
    PENDING = "pending"
    ACTIVE = "active"
    PAUSED = "paused"
    SUSPENDED = "suspended"
    RETIRED = "retired"


class DecisionType(PyEnum):
    EXECUTE = "execute"
    HOLD = "hold"
    QUEUE_FOR_APPROVAL = "queue_for_approval"
    ALERT = "alert"
    VETO = "veto"


class PositionType(PyEnum):
    LENDING = "lending"
    LIQUIDITY = "liquidity"
    STAKING = "staking"
    FARMING = "farming"


class TransactionStatus(PyEnum):
    PENDING = "pending"
    SUBMITTED = "submitted"
    CONFIRMED = "confirmed"
    FAILED = "failed"
    REVERTED = "reverted"


# ============================================
# Agent Models
# ============================================

class Agent(Base):
    """AI Agent registration and configuration."""
    __tablename__ = "agents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id = Column(String(100), unique=True, nullable=False, index=True)
    agent_type = Column(Enum(AgentType), nullable=False)
    status = Column(Enum(AgentStatus), default=AgentStatus.PENDING)
    
    # Configuration
    name = Column(String(255), nullable=False)
    description = Column(Text)
    model_version = Column(String(100))  # LLM model version
    config = Column(JSONB, default={})  # Agent-specific configuration
    
    # Wallet
    wallet_address = Column(String(42))
    
    # Performance metrics
    total_executions = Column(Integer, default=0)
    successful_executions = Column(Integer, default=0)
    total_value_managed = Column(Numeric(36, 18), default=0)
    total_pnl = Column(Numeric(36, 18), default=0)
    
    # Risk metrics
    max_drawdown = Column(Float, default=0)
    sharpe_ratio = Column(Float)
    risk_score = Column(Integer, default=50)
    
    # Limits
    max_position_size = Column(Numeric(36, 18))
    max_daily_volume = Column(Numeric(36, 18))
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_active_at = Column(DateTime)
    
    # Relationships
    decisions = relationship("Decision", back_populates="agent")
    executions = relationship("Execution", back_populates="agent")
    
    __table_args__ = (
        Index('idx_agent_type_status', 'agent_type', 'status'),
    )


class Decision(Base):
    """Agent decision records with full reasoning."""
    __tablename__ = "decisions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id"), nullable=False)
    
    decision_type = Column(Enum(DecisionType), nullable=False)
    action = Column(String(255))
    target_protocol = Column(String(100))
    amount = Column(Numeric(36, 18))
    
    # AI reasoning
    reasoning = Column(Text, nullable=False)
    reasoning_hash = Column(String(66))  # On-chain hash
    confidence = Column(Float, nullable=False)
    risk_score = Column(Integer, nullable=False)
    
    # Context
    market_context = Column(JSONB)
    context_hash = Column(String(66))
    
    # Outcome
    expected_outcome = Column(Text)
    actual_outcome = Column(Text)
    was_successful = Column(Boolean)
    pnl = Column(Numeric(36, 18))
    
    # Approval
    requires_approval = Column(Boolean, default=False)
    approved = Column(Boolean)
    approved_by = Column(String(42))  # Address that approved
    approved_at = Column(DateTime)
    
    # Risk assessment
    risk_assessment = Column(JSONB)
    warnings = Column(JSONB, default=[])
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    executed_at = Column(DateTime)
    
    # Relationships
    agent = relationship("Agent", back_populates="decisions")
    execution = relationship("Execution", back_populates="decision", uselist=False)
    
    __table_args__ = (
        Index('idx_decision_agent_created', 'agent_id', 'created_at'),
        Index('idx_decision_type_created', 'decision_type', 'created_at'),
    )


class Execution(Base):
    """On-chain execution records."""
    __tablename__ = "executions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id"), nullable=False)
    decision_id = Column(UUID(as_uuid=True), ForeignKey("decisions.id"))
    
    # Transaction details
    tx_hash = Column(String(66), unique=True, index=True)
    block_number = Column(Integer)
    gas_used = Column(Integer)
    gas_price = Column(Numeric(36, 18))
    
    # Execution details
    target_contract = Column(String(42))
    function_name = Column(String(100))
    calldata = Column(Text)
    value = Column(Numeric(36, 18), default=0)
    
    # Status
    status = Column(Enum(TransactionStatus), default=TransactionStatus.PENDING)
    error_message = Column(Text)
    
    # Strategy info
    strategy_type = Column(String(100))
    protocol = Column(String(100))
    
    # Financial impact
    amount_in = Column(Numeric(36, 18))
    amount_out = Column(Numeric(36, 18))
    pnl = Column(Numeric(36, 18))
    fees_paid = Column(Numeric(36, 18))
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    confirmed_at = Column(DateTime)
    
    # Relationships
    agent = relationship("Agent", back_populates="executions")
    decision = relationship("Decision", back_populates="execution")
    
    __table_args__ = (
        Index('idx_execution_agent_created', 'agent_id', 'created_at'),
        Index('idx_execution_status', 'status'),
    )


# ============================================
# Position Models
# ============================================

class Position(Base):
    """Active DeFi positions."""
    __tablename__ = "positions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    position_id = Column(Integer, unique=True, index=True)  # On-chain ID
    
    # Position details
    protocol = Column(String(100), nullable=False, index=True)
    protocol_address = Column(String(42))
    asset = Column(String(100), nullable=False)
    asset_address = Column(String(42))
    position_type = Column(Enum(PositionType), nullable=False)
    
    # Amounts
    amount = Column(Numeric(36, 18), nullable=False)
    amount_usd = Column(Numeric(36, 18))
    entry_price = Column(Numeric(36, 18))
    current_price = Column(Numeric(36, 18))
    
    # Performance
    unrealized_pnl = Column(Numeric(36, 18), default=0)
    realized_pnl = Column(Numeric(36, 18), default=0)
    apy = Column(Float)
    
    # Risk metrics
    health_factor = Column(Float)
    liquidation_price = Column(Numeric(36, 18))
    collateral_ratio = Column(Float)
    
    # State
    is_active = Column(Boolean, default=True, index=True)
    opened_at = Column(DateTime, default=datetime.utcnow)
    closed_at = Column(DateTime)
    
    # Opening/closing executions
    open_execution_id = Column(UUID(as_uuid=True), ForeignKey("executions.id"))
    close_execution_id = Column(UUID(as_uuid=True), ForeignKey("executions.id"))
    
    # Metadata
    metadata = Column(JSONB, default={})
    
    __table_args__ = (
        Index('idx_position_protocol_active', 'protocol', 'is_active'),
    )


# ============================================
# Risk Models
# ============================================

class RiskSnapshot(Base):
    """Periodic risk metric snapshots."""
    __tablename__ = "risk_snapshots"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Portfolio metrics
    total_value_usd = Column(Numeric(36, 18), nullable=False)
    
    # VaR metrics
    var_95 = Column(Float)
    var_99 = Column(Float)
    
    # Risk breakdown
    concentration_risk = Column(Float)
    correlation_risk = Column(Float)
    liquidation_risk = Column(Float)
    protocol_risk = Column(Float)
    
    # Drawdown
    current_drawdown = Column(Float)
    max_drawdown = Column(Float)
    high_water_mark = Column(Numeric(36, 18))
    
    # Overall score
    overall_risk_score = Column(Integer, nullable=False)
    
    # Position breakdown
    positions_breakdown = Column(JSONB)
    protocol_exposure = Column(JSONB)
    
    # Timestamp
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    __table_args__ = (
        Index('idx_risk_snapshot_created', 'created_at'),
    )


class Alert(Base):
    """Risk alerts and notifications."""
    __tablename__ = "alerts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Alert details
    severity = Column(String(20), nullable=False)  # info, warning, critical
    category = Column(String(50), nullable=False)  # risk, execution, system
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    
    # Context
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id"))
    decision_id = Column(UUID(as_uuid=True), ForeignKey("decisions.id"))
    position_id = Column(UUID(as_uuid=True), ForeignKey("positions.id"))
    
    # Metadata
    data = Column(JSONB, default={})
    
    # Status
    is_read = Column(Boolean, default=False)
    is_resolved = Column(Boolean, default=False)
    resolved_at = Column(DateTime)
    resolved_by = Column(String(42))
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    __table_args__ = (
        Index('idx_alert_severity_read', 'severity', 'is_read'),
    )


# ============================================
# Market Data Models
# ============================================

class PriceSnapshot(Base):
    """Historical price data."""
    __tablename__ = "price_snapshots"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    token_address = Column(String(42), nullable=False, index=True)
    token_symbol = Column(String(20), nullable=False)
    
    price_usd = Column(Numeric(36, 18), nullable=False)
    source = Column(String(50))  # chainlink, uniswap, etc.
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    __table_args__ = (
        Index('idx_price_token_created', 'token_address', 'created_at'),
    )


class YieldSnapshot(Base):
    """Historical yield data."""
    __tablename__ = "yield_snapshots"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    protocol = Column(String(100), nullable=False, index=True)
    pool_name = Column(String(255), nullable=False)
    pool_address = Column(String(42))
    
    apy = Column(Float, nullable=False)
    tvl_usd = Column(Numeric(36, 18))
    
    # Breakdown
    base_apy = Column(Float)
    reward_apy = Column(Float)
    rewards = Column(JSONB, default=[])
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    __table_args__ = (
        Index('idx_yield_protocol_created', 'protocol', 'created_at'),
    )


# ============================================
# Analytics Models
# ============================================

class PerformanceDaily(Base):
    """Daily performance aggregations."""
    __tablename__ = "performance_daily"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    date = Column(DateTime, nullable=False, unique=True, index=True)
    
    # Portfolio value
    start_value = Column(Numeric(36, 18))
    end_value = Column(Numeric(36, 18))
    high_value = Column(Numeric(36, 18))
    low_value = Column(Numeric(36, 18))
    
    # Returns
    daily_return = Column(Float)
    cumulative_return = Column(Float)
    
    # Activity
    total_trades = Column(Integer, default=0)
    successful_trades = Column(Integer, default=0)
    total_volume = Column(Numeric(36, 18), default=0)
    
    # PnL breakdown
    realized_pnl = Column(Numeric(36, 18), default=0)
    unrealized_pnl = Column(Numeric(36, 18), default=0)
    fees_paid = Column(Numeric(36, 18), default=0)
    
    # Gas
    total_gas_used = Column(Integer, default=0)
    avg_gas_price = Column(Numeric(36, 18))
    
    # By agent type
    pnl_by_agent = Column(JSONB, default={})
    trades_by_agent = Column(JSONB, default={})
    
    created_at = Column(DateTime, default=datetime.utcnow)


class AgentPerformanceDaily(Base):
    """Daily performance by agent."""
    __tablename__ = "agent_performance_daily"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id"), nullable=False)
    date = Column(DateTime, nullable=False, index=True)
    
    # Activity
    decisions_made = Column(Integer, default=0)
    executions = Column(Integer, default=0)
    successful_executions = Column(Integer, default=0)
    
    # Performance
    pnl = Column(Numeric(36, 18), default=0)
    volume = Column(Numeric(36, 18), default=0)
    
    # Risk
    avg_confidence = Column(Float)
    avg_risk_score = Column(Float)
    vetoed_decisions = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        UniqueConstraint('agent_id', 'date', name='uq_agent_date'),
        Index('idx_agent_perf_date', 'date'),
    )


# ============================================
# User/Auth Models
# ============================================

class User(Base):
    """User accounts."""
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    wallet_address = Column(String(42), unique=True, nullable=False, index=True)
    
    # Profile
    username = Column(String(100))
    email = Column(String(255))
    
    # Preferences
    notification_preferences = Column(JSONB, default={})
    risk_preferences = Column(JSONB, default={})
    
    # Auth
    nonce = Column(String(100))  # For wallet signature verification
    last_login = Column(DateTime)
    
    # Status
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Session(Base):
    """User sessions."""
    __tablename__ = "sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    token_hash = Column(String(64), unique=True, nullable=False, index=True)
    
    ip_address = Column(String(45))
    user_agent = Column(String(255))
    
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_session_user', 'user_id'),
    )
