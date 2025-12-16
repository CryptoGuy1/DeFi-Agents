"""Initial schema

Revision ID: 001_initial
Revises: 
Create Date: 2024-01-15

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001_initial'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create enum types
    op.execute("CREATE TYPE agenttype AS ENUM ('yield_optimizer', 'arbitrage_hunter', 'liquidation_protector', 'rebalancer', 'gas_optimizer', 'risk_manager')")
    op.execute("CREATE TYPE agentstatus AS ENUM ('pending', 'active', 'paused', 'suspended', 'retired')")
    op.execute("CREATE TYPE decisiontype AS ENUM ('execute', 'hold', 'queue_for_approval', 'alert', 'veto')")
    op.execute("CREATE TYPE positiontype AS ENUM ('lending', 'liquidity', 'staking', 'farming')")
    op.execute("CREATE TYPE transactionstatus AS ENUM ('pending', 'submitted', 'confirmed', 'failed', 'reverted')")

    # Create agents table
    op.create_table(
        'agents',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('agent_id', sa.String(100), unique=True, nullable=False),
        sa.Column('agent_type', postgresql.ENUM('yield_optimizer', 'arbitrage_hunter', 'liquidation_protector', 'rebalancer', 'gas_optimizer', 'risk_manager', name='agenttype', create_type=False), nullable=False),
        sa.Column('status', postgresql.ENUM('pending', 'active', 'paused', 'suspended', 'retired', name='agentstatus', create_type=False), default='pending'),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('model_version', sa.String(100)),
        sa.Column('config', postgresql.JSONB, default={}),
        sa.Column('wallet_address', sa.String(42)),
        sa.Column('total_executions', sa.Integer, default=0),
        sa.Column('successful_executions', sa.Integer, default=0),
        sa.Column('total_value_managed', sa.Numeric(36, 18), default=0),
        sa.Column('total_pnl', sa.Numeric(36, 18), default=0),
        sa.Column('max_drawdown', sa.Float, default=0),
        sa.Column('sharpe_ratio', sa.Float),
        sa.Column('risk_score', sa.Integer, default=50),
        sa.Column('max_position_size', sa.Numeric(36, 18)),
        sa.Column('max_daily_volume', sa.Numeric(36, 18)),
        sa.Column('created_at', sa.DateTime, default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, default=sa.func.now(), onupdate=sa.func.now()),
        sa.Column('last_active_at', sa.DateTime),
    )
    op.create_index('idx_agent_type_status', 'agents', ['agent_type', 'status'])
    op.create_index('idx_agent_id', 'agents', ['agent_id'])

    # Create decisions table
    op.create_table(
        'decisions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('agent_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('agents.id'), nullable=False),
        sa.Column('decision_type', postgresql.ENUM('execute', 'hold', 'queue_for_approval', 'alert', 'veto', name='decisiontype', create_type=False), nullable=False),
        sa.Column('action', sa.String(255)),
        sa.Column('target_protocol', sa.String(100)),
        sa.Column('amount', sa.Numeric(36, 18)),
        sa.Column('reasoning', sa.Text, nullable=False),
        sa.Column('reasoning_hash', sa.String(66)),
        sa.Column('confidence', sa.Float, nullable=False),
        sa.Column('risk_score', sa.Integer, nullable=False),
        sa.Column('market_context', postgresql.JSONB),
        sa.Column('context_hash', sa.String(66)),
        sa.Column('expected_outcome', sa.Text),
        sa.Column('actual_outcome', sa.Text),
        sa.Column('was_successful', sa.Boolean),
        sa.Column('pnl', sa.Numeric(36, 18)),
        sa.Column('requires_approval', sa.Boolean, default=False),
        sa.Column('approved', sa.Boolean),
        sa.Column('approved_by', sa.String(42)),
        sa.Column('approved_at', sa.DateTime),
        sa.Column('risk_assessment', postgresql.JSONB),
        sa.Column('warnings', postgresql.JSONB, default=[]),
        sa.Column('created_at', sa.DateTime, default=sa.func.now()),
        sa.Column('executed_at', sa.DateTime),
    )
    op.create_index('idx_decision_agent_created', 'decisions', ['agent_id', 'created_at'])
    op.create_index('idx_decision_type_created', 'decisions', ['decision_type', 'created_at'])

    # Create executions table
    op.create_table(
        'executions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('agent_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('agents.id'), nullable=False),
        sa.Column('decision_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('decisions.id')),
        sa.Column('tx_hash', sa.String(66), unique=True),
        sa.Column('block_number', sa.Integer),
        sa.Column('gas_used', sa.Integer),
        sa.Column('gas_price', sa.Numeric(36, 18)),
        sa.Column('target_contract', sa.String(42)),
        sa.Column('function_name', sa.String(100)),
        sa.Column('calldata', sa.Text),
        sa.Column('value', sa.Numeric(36, 18), default=0),
        sa.Column('status', postgresql.ENUM('pending', 'submitted', 'confirmed', 'failed', 'reverted', name='transactionstatus', create_type=False), default='pending'),
        sa.Column('error_message', sa.Text),
        sa.Column('strategy_type', sa.String(100)),
        sa.Column('protocol', sa.String(100)),
        sa.Column('amount_in', sa.Numeric(36, 18)),
        sa.Column('amount_out', sa.Numeric(36, 18)),
        sa.Column('pnl', sa.Numeric(36, 18)),
        sa.Column('fees_paid', sa.Numeric(36, 18)),
        sa.Column('created_at', sa.DateTime, default=sa.func.now()),
        sa.Column('confirmed_at', sa.DateTime),
    )
    op.create_index('idx_execution_tx_hash', 'executions', ['tx_hash'])
    op.create_index('idx_execution_agent_created', 'executions', ['agent_id', 'created_at'])
    op.create_index('idx_execution_status', 'executions', ['status'])

    # Create positions table
    op.create_table(
        'positions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('position_id', sa.Integer, unique=True),
        sa.Column('protocol', sa.String(100), nullable=False),
        sa.Column('protocol_address', sa.String(42)),
        sa.Column('asset', sa.String(100), nullable=False),
        sa.Column('asset_address', sa.String(42)),
        sa.Column('position_type', postgresql.ENUM('lending', 'liquidity', 'staking', 'farming', name='positiontype', create_type=False), nullable=False),
        sa.Column('amount', sa.Numeric(36, 18), nullable=False),
        sa.Column('amount_usd', sa.Numeric(36, 18)),
        sa.Column('entry_price', sa.Numeric(36, 18)),
        sa.Column('current_price', sa.Numeric(36, 18)),
        sa.Column('unrealized_pnl', sa.Numeric(36, 18), default=0),
        sa.Column('realized_pnl', sa.Numeric(36, 18), default=0),
        sa.Column('apy', sa.Float),
        sa.Column('health_factor', sa.Float),
        sa.Column('liquidation_price', sa.Numeric(36, 18)),
        sa.Column('collateral_ratio', sa.Float),
        sa.Column('is_active', sa.Boolean, default=True),
        sa.Column('opened_at', sa.DateTime, default=sa.func.now()),
        sa.Column('closed_at', sa.DateTime),
        sa.Column('open_execution_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('executions.id')),
        sa.Column('close_execution_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('executions.id')),
        sa.Column('metadata', postgresql.JSONB, default={}),
    )
    op.create_index('idx_position_id', 'positions', ['position_id'])
    op.create_index('idx_position_protocol_active', 'positions', ['protocol', 'is_active'])

    # Create risk_snapshots table
    op.create_table(
        'risk_snapshots',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('total_value_usd', sa.Numeric(36, 18), nullable=False),
        sa.Column('var_95', sa.Float),
        sa.Column('var_99', sa.Float),
        sa.Column('concentration_risk', sa.Float),
        sa.Column('correlation_risk', sa.Float),
        sa.Column('liquidation_risk', sa.Float),
        sa.Column('protocol_risk', sa.Float),
        sa.Column('current_drawdown', sa.Float),
        sa.Column('max_drawdown', sa.Float),
        sa.Column('high_water_mark', sa.Numeric(36, 18)),
        sa.Column('overall_risk_score', sa.Integer, nullable=False),
        sa.Column('positions_breakdown', postgresql.JSONB),
        sa.Column('protocol_exposure', postgresql.JSONB),
        sa.Column('created_at', sa.DateTime, default=sa.func.now()),
    )
    op.create_index('idx_risk_snapshot_created', 'risk_snapshots', ['created_at'])

    # Create alerts table
    op.create_table(
        'alerts',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('severity', sa.String(20), nullable=False),
        sa.Column('category', sa.String(50), nullable=False),
        sa.Column('title', sa.String(255), nullable=False),
        sa.Column('message', sa.Text, nullable=False),
        sa.Column('agent_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('agents.id')),
        sa.Column('decision_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('decisions.id')),
        sa.Column('position_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('positions.id')),
        sa.Column('data', postgresql.JSONB, default={}),
        sa.Column('is_read', sa.Boolean, default=False),
        sa.Column('is_resolved', sa.Boolean, default=False),
        sa.Column('resolved_at', sa.DateTime),
        sa.Column('resolved_by', sa.String(42)),
        sa.Column('created_at', sa.DateTime, default=sa.func.now()),
    )
    op.create_index('idx_alert_severity_read', 'alerts', ['severity', 'is_read'])
    op.create_index('idx_alert_created', 'alerts', ['created_at'])

    # Create price_snapshots table
    op.create_table(
        'price_snapshots',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('token_address', sa.String(42), nullable=False),
        sa.Column('token_symbol', sa.String(20), nullable=False),
        sa.Column('price_usd', sa.Numeric(36, 18), nullable=False),
        sa.Column('source', sa.String(50)),
        sa.Column('created_at', sa.DateTime, default=sa.func.now()),
    )
    op.create_index('idx_price_token_created', 'price_snapshots', ['token_address', 'created_at'])

    # Create yield_snapshots table
    op.create_table(
        'yield_snapshots',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('protocol', sa.String(100), nullable=False),
        sa.Column('pool_name', sa.String(255), nullable=False),
        sa.Column('pool_address', sa.String(42)),
        sa.Column('apy', sa.Float, nullable=False),
        sa.Column('tvl_usd', sa.Numeric(36, 18)),
        sa.Column('base_apy', sa.Float),
        sa.Column('reward_apy', sa.Float),
        sa.Column('rewards', postgresql.JSONB, default=[]),
        sa.Column('created_at', sa.DateTime, default=sa.func.now()),
    )
    op.create_index('idx_yield_protocol_created', 'yield_snapshots', ['protocol', 'created_at'])

    # Create performance_daily table
    op.create_table(
        'performance_daily',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('date', sa.DateTime, nullable=False, unique=True),
        sa.Column('start_value', sa.Numeric(36, 18)),
        sa.Column('end_value', sa.Numeric(36, 18)),
        sa.Column('high_value', sa.Numeric(36, 18)),
        sa.Column('low_value', sa.Numeric(36, 18)),
        sa.Column('daily_return', sa.Float),
        sa.Column('cumulative_return', sa.Float),
        sa.Column('total_trades', sa.Integer, default=0),
        sa.Column('successful_trades', sa.Integer, default=0),
        sa.Column('total_volume', sa.Numeric(36, 18), default=0),
        sa.Column('realized_pnl', sa.Numeric(36, 18), default=0),
        sa.Column('unrealized_pnl', sa.Numeric(36, 18), default=0),
        sa.Column('fees_paid', sa.Numeric(36, 18), default=0),
        sa.Column('total_gas_used', sa.Integer, default=0),
        sa.Column('avg_gas_price', sa.Numeric(36, 18)),
        sa.Column('pnl_by_agent', postgresql.JSONB, default={}),
        sa.Column('trades_by_agent', postgresql.JSONB, default={}),
        sa.Column('created_at', sa.DateTime, default=sa.func.now()),
    )
    op.create_index('idx_performance_date', 'performance_daily', ['date'])

    # Create agent_performance_daily table
    op.create_table(
        'agent_performance_daily',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('agent_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('agents.id'), nullable=False),
        sa.Column('date', sa.DateTime, nullable=False),
        sa.Column('decisions_made', sa.Integer, default=0),
        sa.Column('executions', sa.Integer, default=0),
        sa.Column('successful_executions', sa.Integer, default=0),
        sa.Column('pnl', sa.Numeric(36, 18), default=0),
        sa.Column('volume', sa.Numeric(36, 18), default=0),
        sa.Column('avg_confidence', sa.Float),
        sa.Column('avg_risk_score', sa.Float),
        sa.Column('vetoed_decisions', sa.Integer, default=0),
        sa.Column('created_at', sa.DateTime, default=sa.func.now()),
        sa.UniqueConstraint('agent_id', 'date', name='uq_agent_date'),
    )
    op.create_index('idx_agent_perf_date', 'agent_performance_daily', ['date'])

    # Create users table
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('wallet_address', sa.String(42), unique=True, nullable=False),
        sa.Column('username', sa.String(100)),
        sa.Column('email', sa.String(255)),
        sa.Column('notification_preferences', postgresql.JSONB, default={}),
        sa.Column('risk_preferences', postgresql.JSONB, default={}),
        sa.Column('nonce', sa.String(100)),
        sa.Column('last_login', sa.DateTime),
        sa.Column('is_active', sa.Boolean, default=True),
        sa.Column('is_admin', sa.Boolean, default=False),
        sa.Column('created_at', sa.DateTime, default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index('idx_user_wallet', 'users', ['wallet_address'])

    # Create sessions table
    op.create_table(
        'sessions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('token_hash', sa.String(64), unique=True, nullable=False),
        sa.Column('ip_address', sa.String(45)),
        sa.Column('user_agent', sa.String(255)),
        sa.Column('expires_at', sa.DateTime, nullable=False),
        sa.Column('created_at', sa.DateTime, default=sa.func.now()),
    )
    op.create_index('idx_session_token', 'sessions', ['token_hash'])
    op.create_index('idx_session_user', 'sessions', ['user_id'])


def downgrade() -> None:
    op.drop_table('sessions')
    op.drop_table('users')
    op.drop_table('agent_performance_daily')
    op.drop_table('performance_daily')
    op.drop_table('yield_snapshots')
    op.drop_table('price_snapshots')
    op.drop_table('alerts')
    op.drop_table('risk_snapshots')
    op.drop_table('positions')
    op.drop_table('executions')
    op.drop_table('decisions')
    op.drop_table('agents')
    
    op.execute("DROP TYPE transactionstatus")
    op.execute("DROP TYPE positiontype")
    op.execute("DROP TYPE decisiontype")
    op.execute("DROP TYPE agentstatus")
    op.execute("DROP TYPE agenttype")
