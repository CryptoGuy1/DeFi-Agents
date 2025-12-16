-- Database Initialization Script
-- This runs automatically when PostgreSQL container starts

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Create additional indexes for performance
-- (Most indexes are created by Alembic migration, but these are extras)

-- Partial index for active positions
CREATE INDEX IF NOT EXISTS idx_positions_active 
ON positions (protocol, asset) 
WHERE is_active = true;

-- Partial index for unread alerts
CREATE INDEX IF NOT EXISTS idx_alerts_unread 
ON alerts (created_at DESC) 
WHERE is_read = false;

-- Partial index for pending executions
CREATE INDEX IF NOT EXISTS idx_executions_pending 
ON executions (created_at) 
WHERE status = 'pending';

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create trigger for agents table
DROP TRIGGER IF EXISTS update_agents_updated_at ON agents;
CREATE TRIGGER update_agents_updated_at
    BEFORE UPDATE ON agents
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Create trigger for users table
DROP TRIGGER IF EXISTS update_users_updated_at ON users;
CREATE TRIGGER update_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Function to calculate agent success rate
CREATE OR REPLACE FUNCTION get_agent_success_rate(agent_uuid UUID)
RETURNS NUMERIC AS $$
DECLARE
    total_count INTEGER;
    success_count INTEGER;
BEGIN
    SELECT COUNT(*), COUNT(*) FILTER (WHERE was_successful = true)
    INTO total_count, success_count
    FROM decisions
    WHERE agent_id = agent_uuid 
    AND decision_type = 'execute'
    AND was_successful IS NOT NULL;
    
    IF total_count = 0 THEN
        RETURN 0;
    END IF;
    
    RETURN ROUND((success_count::NUMERIC / total_count) * 100, 2);
END;
$$ LANGUAGE plpgsql;

-- Function to get portfolio value at a specific time
CREATE OR REPLACE FUNCTION get_portfolio_value_at(target_time TIMESTAMP)
RETURNS NUMERIC AS $$
DECLARE
    result NUMERIC;
BEGIN
    SELECT end_value INTO result
    FROM performance_daily
    WHERE date <= target_time
    ORDER BY date DESC
    LIMIT 1;
    
    RETURN COALESCE(result, 0);
END;
$$ LANGUAGE plpgsql;

-- View for agent summary
CREATE OR REPLACE VIEW agent_summary AS
SELECT 
    a.id,
    a.agent_id,
    a.name,
    a.agent_type,
    a.status,
    a.total_executions,
    a.successful_executions,
    a.total_pnl,
    a.risk_score,
    a.last_active_at,
    get_agent_success_rate(a.id) as success_rate,
    (SELECT COUNT(*) FROM decisions d WHERE d.agent_id = a.id AND d.created_at > NOW() - INTERVAL '24 hours') as decisions_24h,
    (SELECT SUM(pnl) FROM decisions d WHERE d.agent_id = a.id AND d.created_at > NOW() - INTERVAL '24 hours') as pnl_24h
FROM agents a;

-- View for recent high-value decisions
CREATE OR REPLACE VIEW high_value_decisions AS
SELECT 
    d.id,
    d.agent_id,
    a.name as agent_name,
    d.decision_type,
    d.action,
    d.target_protocol,
    d.amount,
    d.confidence,
    d.risk_score,
    d.reasoning,
    d.requires_approval,
    d.approved,
    d.created_at
FROM decisions d
JOIN agents a ON d.agent_id = a.id
WHERE d.amount > 10000
ORDER BY d.created_at DESC;

-- View for active positions with PnL
CREATE OR REPLACE VIEW position_summary AS
SELECT 
    p.id,
    p.protocol,
    p.asset,
    p.position_type,
    p.amount,
    p.amount_usd,
    p.entry_price,
    p.current_price,
    p.unrealized_pnl,
    p.health_factor,
    p.apy,
    p.opened_at,
    CASE 
        WHEN p.entry_price > 0 THEN 
            ROUND(((p.current_price - p.entry_price) / p.entry_price) * 100, 2)
        ELSE 0
    END as price_change_pct
FROM positions p
WHERE p.is_active = true;

-- View for daily performance metrics
CREATE OR REPLACE VIEW performance_metrics AS
SELECT 
    date,
    daily_return,
    cumulative_return,
    total_trades,
    successful_trades,
    CASE 
        WHEN total_trades > 0 THEN 
            ROUND((successful_trades::NUMERIC / total_trades) * 100, 2)
        ELSE 0
    END as win_rate,
    realized_pnl,
    fees_paid,
    total_gas_used
FROM performance_daily
ORDER BY date DESC;

-- Grant permissions (adjust as needed for your setup)
-- GRANT SELECT ON agent_summary TO defi_agents;
-- GRANT SELECT ON high_value_decisions TO defi_agents;
-- GRANT SELECT ON position_summary TO defi_agents;
-- GRANT SELECT ON performance_metrics TO defi_agents;

-- Log initialization
DO $$
BEGIN
    RAISE NOTICE 'Database initialization complete at %', NOW();
END $$;
