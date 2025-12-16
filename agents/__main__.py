#!/usr/bin/env python3
"""
DeFi Agents CLI
===============
Command-line interface for running and managing DeFi agents.
"""

import asyncio
import argparse
import sys
from datetime import datetime
from loguru import logger

# Configure logging
logger.remove()
logger.add(
    sys.stderr,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO"
)
logger.add(
    "logs/agents_{time}.log",
    rotation="1 day",
    retention="7 days",
    level="DEBUG"
)


def run_orchestrator(args):
    """Run the agent orchestrator."""
    from crews import AgentOrchestrator
    
    async def main():
        logger.info("Starting DeFi Agent Orchestrator...")
        
        orchestrator = AgentOrchestrator()
        orchestrator.initialize_agents()
        
        try:
            await orchestrator.start()
        except KeyboardInterrupt:
            logger.info("Received shutdown signal")
            orchestrator.stop()
    
    asyncio.run(main())


def run_backtest(args):
    """Run a backtest simulation."""
    from datetime import timedelta
    from backtesting import BacktestEngine, BacktestConfig
    
    async def main():
        logger.info("Starting backtest simulation...")
        
        config = BacktestConfig(
            start_date=datetime.fromisoformat(args.start_date),
            end_date=datetime.fromisoformat(args.end_date),
            initial_capital=args.capital,
            agents_enabled=args.agents.split(",") if args.agents else [
                "yield_optimizer",
                "arbitrage_hunter",
                "rebalancer",
            ],
        )
        
        engine = BacktestEngine(config)
        
        # Progress callback
        def on_step(state):
            if len(engine.result.equity_curve) % 100 == 0:
                logger.info(f"Progress: {state.timestamp} | Value: ${state.total_value_usd:,.2f} | PnL: {state.pnl:.2f}%")
        
        engine.on_step = on_step
        
        result = await engine.run()
        
        logger.info("=" * 60)
        logger.info("BACKTEST RESULTS")
        logger.info("=" * 60)
        logger.info(f"Status: {result.status.value}")
        logger.info(f"Total Return: {result.total_return:.2f}%")
        logger.info(f"Annualized Return: {result.annualized_return:.2f}%")
        logger.info(f"Sharpe Ratio: {result.sharpe_ratio:.2f}")
        logger.info(f"Max Drawdown: {result.max_drawdown:.2f}%")
        logger.info(f"Win Rate: {result.win_rate:.2f}%")
        logger.info(f"Total Trades: {result.total_trades}")
        logger.info("=" * 60)
        
        # Save results
        if args.output:
            import json
            with open(args.output, "w") as f:
                json.dump(result.to_dict(), f, indent=2, default=str)
            logger.info(f"Results saved to {args.output}")
    
    asyncio.run(main())


def run_single_agent(args):
    """Run a single agent for testing."""
    from crews import (
        YieldOptimizerAgent,
        ArbitrageHunterAgent,
        RiskManagerAgent,
        RebalancerAgent,
        GasOptimizerAgent,
        LiquidationProtectorAgent,
        MarketContext,
    )
    
    agent_classes = {
        "yield_optimizer": YieldOptimizerAgent,
        "arbitrage_hunter": ArbitrageHunterAgent,
        "risk_manager": RiskManagerAgent,
        "rebalancer": RebalancerAgent,
        "gas_optimizer": GasOptimizerAgent,
        "liquidation_protector": LiquidationProtectorAgent,
    }
    
    if args.type not in agent_classes:
        logger.error(f"Unknown agent type: {args.type}")
        logger.info(f"Available types: {list(agent_classes.keys())}")
        return
    
    async def main():
        logger.info(f"Running {args.type} agent...")
        
        # Create agent
        agent_class = agent_classes[args.type]
        agent = agent_class(f"{args.type}_cli")
        
        # Create mock context
        context = MarketContext(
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
                    ],
                    "compound": [
                        {"name": "USDC", "apy": 4.2, "tvl": 2_000_000_000, "risk": "low"},
                    ],
                },
                "prices": {
                    "ETH/USDC": {"uniswap": 2500.50, "curve": 2499.80},
                },
                "portfolio": {"total_value": 100000},
            },
        )
        
        # Analyze
        decision = await agent.analyze(context)
        
        logger.info("=" * 60)
        logger.info("AGENT DECISION")
        logger.info("=" * 60)
        logger.info(f"Decision Type: {decision.decision_type.value}")
        logger.info(f"Action: {decision.action}")
        logger.info(f"Protocol: {decision.target_protocol}")
        logger.info(f"Amount: {decision.amount}")
        logger.info(f"Confidence: {decision.confidence:.2%}")
        logger.info(f"Risk Score: {decision.risk_score}")
        logger.info(f"Reasoning: {decision.reasoning}")
        logger.info("=" * 60)
    
    asyncio.run(main())


def show_status(args):
    """Show current system status."""
    import requests
    
    api_url = args.api_url or "http://localhost:8000"
    
    try:
        # Get orchestrator status
        response = requests.get(f"{api_url}/api/orchestrator/status")
        status = response.json()
        
        print("\n" + "=" * 60)
        print("DEFI AGENTS STATUS")
        print("=" * 60)
        print(f"Orchestrator: {status.get('status', 'unknown')}")
        print(f"Cycle Count: {status.get('cycle_count', 0)}")
        print(f"Active Agents: {status.get('agents_active', 0)}")
        print(f"Pending Approvals: {status.get('pending_approvals', 0)}")
        
        # Get agents
        response = requests.get(f"{api_url}/api/agents")
        agents = response.json()
        
        print("\nAGENTS:")
        for agent in agents:
            print(f"  - {agent['name']}: {agent['status']} (PnL: ${agent.get('total_pnl', 0):,.2f})")
        
        # Get risk metrics
        response = requests.get(f"{api_url}/api/risk/metrics")
        risk = response.json()
        
        print(f"\nRISK SCORE: {risk.get('overall_score', 0)}/100")
        print(f"VaR (95%): {risk.get('var_95', 0):.2f}%")
        print(f"Max Drawdown: {risk.get('max_drawdown', 0):.2f}%")
        print("=" * 60 + "\n")
        
    except requests.exceptions.ConnectionError:
        logger.error(f"Could not connect to API at {api_url}")
        logger.info("Make sure the backend is running: uvicorn api.main:app")


def main():
    parser = argparse.ArgumentParser(
        description="DeFi Agents Framework CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run the orchestrator
  python -m agents run
  
  # Run a backtest
  python -m agents backtest --start 2023-01-01 --end 2024-01-01 --capital 100000
  
  # Test a single agent
  python -m agents test --type yield_optimizer
  
  # Check system status
  python -m agents status
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Run orchestrator
    run_parser = subparsers.add_parser("run", help="Run the agent orchestrator")
    run_parser.set_defaults(func=run_orchestrator)
    
    # Backtest
    backtest_parser = subparsers.add_parser("backtest", help="Run a backtest simulation")
    backtest_parser.add_argument("--start", dest="start_date", required=True, help="Start date (YYYY-MM-DD)")
    backtest_parser.add_argument("--end", dest="end_date", required=True, help="End date (YYYY-MM-DD)")
    backtest_parser.add_argument("--capital", type=float, default=100000, help="Initial capital (default: 100000)")
    backtest_parser.add_argument("--agents", help="Comma-separated list of agents to enable")
    backtest_parser.add_argument("--output", "-o", help="Output file for results (JSON)")
    backtest_parser.set_defaults(func=run_backtest)
    
    # Test single agent
    test_parser = subparsers.add_parser("test", help="Test a single agent")
    test_parser.add_argument("--type", "-t", required=True, help="Agent type to test")
    test_parser.set_defaults(func=run_single_agent)
    
    # Status
    status_parser = subparsers.add_parser("status", help="Show system status")
    status_parser.add_argument("--api-url", help="API URL (default: http://localhost:8000)")
    status_parser.set_defaults(func=show_status)
    
    args = parser.parse_args()
    
    if args.command is None:
        parser.print_help()
        return
    
    args.func(args)


if __name__ == "__main__":
    main()
