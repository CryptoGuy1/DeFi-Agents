"""
DeFi Protocol Tools
===================
Tools for interacting with DeFi protocols.
Used by agents to fetch data and execute transactions.
"""

import asyncio
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from decimal import Decimal

from loguru import logger
from web3 import AsyncWeb3
from web3.middleware import geth_poa_middleware
import aiohttp

from config.settings import settings


@dataclass
class TokenInfo:
    """Token information."""
    address: str
    symbol: str
    decimals: int
    price_usd: float


@dataclass
class PoolInfo:
    """Liquidity pool information."""
    address: str
    protocol: str
    token0: TokenInfo
    token1: TokenInfo
    reserve0: float
    reserve1: float
    fee: float
    tvl_usd: float
    volume_24h: float
    apy: float


class BaseTool(ABC):
    """Base class for all DeFi tools."""
    
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
    
    @abstractmethod
    async def execute(self, **kwargs) -> Any:
        """Execute the tool."""
        pass


class PriceOracleTool(BaseTool):
    """Tool for fetching asset prices from oracles."""
    
    # Chainlink price feed addresses (Ethereum mainnet)
    PRICE_FEEDS = {
        "ETH": "0x5f4eC3Df9cbd43714FE2740f5E3616155c5b8419",
        "BTC": "0xF4030086522a5bEEa4988F8cA5B36dbC97BeE88c",
        "USDC": "0x8fFfFfd4AfB6115b954Bd326cbe7B4BA576818f6",
        "DAI": "0xAed0c38402a5d19df6E4c03F4E2DceD6e29c1ee9",
        "LINK": "0x2c1d072e956AFFC0D435Cb7AC38EF18d24d9127c",
    }
    
    # Chainlink AggregatorV3 ABI (minimal)
    AGGREGATOR_ABI = [
        {
            "inputs": [],
            "name": "latestRoundData",
            "outputs": [
                {"name": "roundId", "type": "uint80"},
                {"name": "answer", "type": "int256"},
                {"name": "startedAt", "type": "uint256"},
                {"name": "updatedAt", "type": "uint256"},
                {"name": "answeredInRound", "type": "uint80"},
            ],
            "stateMutability": "view",
            "type": "function",
        },
        {
            "inputs": [],
            "name": "decimals",
            "outputs": [{"name": "", "type": "uint8"}],
            "stateMutability": "view",
            "type": "function",
        },
    ]
    
    def __init__(self):
        super().__init__(
            name="price_oracle",
            description="Fetch asset prices from Chainlink oracles"
        )
        self.web3: Optional[AsyncWeb3] = None
    
    async def _get_web3(self) -> AsyncWeb3:
        """Get or create Web3 instance."""
        if self.web3 is None:
            self.web3 = AsyncWeb3(AsyncWeb3.AsyncHTTPProvider(settings.BLOCKCHAIN_RPC_URL))
        return self.web3
    
    async def execute(self, asset: str) -> Optional[float]:
        """Get price for an asset."""
        if asset not in self.PRICE_FEEDS:
            logger.warning(f"No price feed for {asset}")
            return None
        
        try:
            web3 = await self._get_web3()
            feed_address = self.PRICE_FEEDS[asset]
            
            contract = web3.eth.contract(
                address=web3.to_checksum_address(feed_address),
                abi=self.AGGREGATOR_ABI
            )
            
            # Get latest price
            round_data = await contract.functions.latestRoundData().call()
            decimals = await contract.functions.decimals().call()
            
            price = round_data[1] / (10 ** decimals)
            
            return float(price)
            
        except Exception as e:
            logger.error(f"Error fetching price for {asset}: {e}")
            return None
    
    async def get_multiple_prices(self, assets: List[str]) -> Dict[str, float]:
        """Get prices for multiple assets."""
        tasks = [self.execute(asset) for asset in assets]
        results = await asyncio.gather(*tasks)
        
        return {
            asset: price 
            for asset, price in zip(assets, results) 
            if price is not None
        }


class UniswapTool(BaseTool):
    """Tool for interacting with Uniswap V3."""
    
    # Uniswap V3 contract addresses
    ROUTER_ADDRESS = "0xE592427A0AEce92De3Edee1F18E0157C05861564"
    QUOTER_ADDRESS = "0xb27308f9F90D607463bb33eA1BeBb41C27CE5AB6"
    FACTORY_ADDRESS = "0x1F98431c8aD98523631AE4a59f267346ea31F984"
    
    def __init__(self):
        super().__init__(
            name="uniswap",
            description="Interact with Uniswap V3 for swaps and liquidity"
        )
        self.web3: Optional[AsyncWeb3] = None
    
    async def execute(
        self,
        action: str,
        token_in: str = None,
        token_out: str = None,
        amount: float = None,
        **kwargs
    ) -> Any:
        """Execute Uniswap action."""
        if action == "quote":
            return await self.get_quote(token_in, token_out, amount)
        elif action == "swap":
            return await self.swap(token_in, token_out, amount, **kwargs)
        else:
            raise ValueError(f"Unknown action: {action}")
    
    async def get_quote(
        self,
        token_in: str,
        token_out: str,
        amount_in: float,
        fee: int = 3000
    ) -> Optional[float]:
        """Get quote for a swap."""
        # In production, would call Quoter contract
        # Simulated for structure
        logger.info(f"Getting quote: {amount_in} {token_in} -> {token_out}")
        
        # Would implement actual quote logic
        return amount_in * 0.997  # Simulated with 0.3% fee
    
    async def swap(
        self,
        token_in: str,
        token_out: str,
        amount_in: float,
        min_amount_out: float,
        recipient: str,
        deadline: int = None
    ) -> Tuple[bool, str]:
        """Execute a swap."""
        logger.info(f"Executing swap: {amount_in} {token_in} -> {token_out}")
        
        # In production, would:
        # 1. Approve token spending
        # 2. Call router.exactInputSingle()
        # 3. Wait for confirmation
        
        return True, "Swap executed (simulated)"
    
    async def get_pool_info(
        self,
        token0: str,
        token1: str,
        fee: int = 3000
    ) -> Optional[Dict]:
        """Get pool information."""
        # Would fetch from factory and pool contracts
        return {
            "token0": token0,
            "token1": token1,
            "fee": fee,
            "liquidity": 1000000,
            "sqrtPriceX96": 0,
        }


class AaveTool(BaseTool):
    """Tool for interacting with Aave V3."""
    
    # Aave V3 addresses (Ethereum mainnet)
    POOL_ADDRESS = "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2"
    ORACLE_ADDRESS = "0x54586bE62E3c3580375aE3723C145253060Ca0C2"
    
    def __init__(self):
        super().__init__(
            name="aave",
            description="Interact with Aave V3 for lending and borrowing"
        )
    
    async def execute(self, action: str, **kwargs) -> Any:
        """Execute Aave action."""
        if action == "supply":
            return await self.supply(**kwargs)
        elif action == "withdraw":
            return await self.withdraw(**kwargs)
        elif action == "borrow":
            return await self.borrow(**kwargs)
        elif action == "repay":
            return await self.repay(**kwargs)
        elif action == "get_position":
            return await self.get_user_position(**kwargs)
        elif action == "get_rates":
            return await self.get_reserve_rates(**kwargs)
        else:
            raise ValueError(f"Unknown action: {action}")
    
    async def supply(
        self,
        asset: str,
        amount: float,
        on_behalf_of: str = None
    ) -> Tuple[bool, str]:
        """Supply assets to Aave."""
        logger.info(f"Supplying {amount} {asset} to Aave")
        # Would implement actual supply logic
        return True, "Supply executed (simulated)"
    
    async def withdraw(
        self,
        asset: str,
        amount: float,
        to: str = None
    ) -> Tuple[bool, str]:
        """Withdraw assets from Aave."""
        logger.info(f"Withdrawing {amount} {asset} from Aave")
        return True, "Withdraw executed (simulated)"
    
    async def borrow(
        self,
        asset: str,
        amount: float,
        interest_rate_mode: int = 2,  # Variable
        on_behalf_of: str = None
    ) -> Tuple[bool, str]:
        """Borrow assets from Aave."""
        logger.info(f"Borrowing {amount} {asset} from Aave")
        return True, "Borrow executed (simulated)"
    
    async def repay(
        self,
        asset: str,
        amount: float,
        interest_rate_mode: int = 2,
        on_behalf_of: str = None
    ) -> Tuple[bool, str]:
        """Repay borrowed assets."""
        logger.info(f"Repaying {amount} {asset} to Aave")
        return True, "Repay executed (simulated)"
    
    async def get_user_position(self, user: str) -> Dict[str, Any]:
        """Get user's position in Aave."""
        # Would call getUserAccountData()
        return {
            "total_collateral_usd": 100000,
            "total_debt_usd": 40000,
            "available_borrow_usd": 35000,
            "current_liquidation_threshold": 0.825,
            "ltv": 0.80,
            "health_factor": 2.06,
        }
    
    async def get_reserve_rates(self, asset: str) -> Dict[str, float]:
        """Get supply and borrow rates for an asset."""
        # Would call getReserveData()
        return {
            "supply_apy": 0.045,  # 4.5%
            "variable_borrow_apy": 0.055,  # 5.5%
            "stable_borrow_apy": 0.065,  # 6.5%
            "utilization_rate": 0.75,
        }


class GasEstimatorTool(BaseTool):
    """Tool for estimating and optimizing gas costs."""
    
    def __init__(self):
        super().__init__(
            name="gas_estimator",
            description="Estimate gas costs and find optimal execution times"
        )
        self.gas_history: List[Dict] = []
    
    async def execute(self, action: str = "current", **kwargs) -> Any:
        """Execute gas estimation."""
        if action == "current":
            return await self.get_current_gas()
        elif action == "estimate":
            return await self.estimate_transaction(**kwargs)
        elif action == "optimal_time":
            return await self.find_optimal_time(**kwargs)
        else:
            raise ValueError(f"Unknown action: {action}")
    
    async def get_current_gas(self) -> Dict[str, float]:
        """Get current gas prices."""
        # Would fetch from node or gas API
        return {
            "slow": 20.0,      # gwei
            "standard": 25.0,
            "fast": 35.0,
            "instant": 50.0,
            "base_fee": 20.0,
            "priority_fee": 2.0,
        }
    
    async def estimate_transaction(
        self,
        tx_type: str,
        complexity: str = "standard"
    ) -> Dict[str, Any]:
        """Estimate gas for a transaction type."""
        # Gas estimates for common operations
        gas_estimates = {
            "erc20_transfer": 65000,
            "erc20_approve": 46000,
            "uniswap_swap": 150000,
            "aave_supply": 250000,
            "aave_borrow": 300000,
            "compound_supply": 200000,
        }
        
        gas_used = gas_estimates.get(tx_type, 100000)
        gas_prices = await self.get_current_gas()
        
        # Calculate costs at different speeds
        eth_price = 2500  # Would fetch from oracle
        
        return {
            "gas_used": gas_used,
            "slow": {
                "gwei": gas_prices["slow"],
                "eth": (gas_used * gas_prices["slow"]) / 1e9,
                "usd": (gas_used * gas_prices["slow"] * eth_price) / 1e9,
            },
            "standard": {
                "gwei": gas_prices["standard"],
                "eth": (gas_used * gas_prices["standard"]) / 1e9,
                "usd": (gas_used * gas_prices["standard"] * eth_price) / 1e9,
            },
            "fast": {
                "gwei": gas_prices["fast"],
                "eth": (gas_used * gas_prices["fast"]) / 1e9,
                "usd": (gas_used * gas_prices["fast"] * eth_price) / 1e9,
            },
        }
    
    async def find_optimal_time(
        self,
        max_delay_hours: int = 24,
        target_percentile: int = 25
    ) -> Dict[str, Any]:
        """Find optimal time for transaction based on historical gas prices."""
        # Would analyze historical data
        # Simulated response
        return {
            "recommended_time": "03:00 UTC",  # Usually lowest gas
            "expected_gas_gwei": 18.0,
            "current_gas_gwei": 25.0,
            "potential_savings_percent": 28,
            "confidence": 0.75,
        }


class DeFiLlamaTool(BaseTool):
    """Tool for fetching DeFi data from DefiLlama API."""
    
    BASE_URL = "https://api.llama.fi"
    
    def __init__(self):
        super().__init__(
            name="defillama",
            description="Fetch DeFi protocol data from DefiLlama"
        )
    
    async def execute(self, action: str, **kwargs) -> Any:
        """Execute DefiLlama query."""
        if action == "protocol_tvl":
            return await self.get_protocol_tvl(**kwargs)
        elif action == "yields":
            return await self.get_yields(**kwargs)
        elif action == "protocol_list":
            return await self.get_protocols()
        else:
            raise ValueError(f"Unknown action: {action}")
    
    async def _fetch(self, endpoint: str) -> Optional[Dict]:
        """Fetch data from API."""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.BASE_URL}{endpoint}") as response:
                    if response.status == 200:
                        return await response.json()
        except Exception as e:
            logger.error(f"DefiLlama API error: {e}")
        return None
    
    async def get_protocol_tvl(self, protocol: str) -> Optional[Dict]:
        """Get TVL for a specific protocol."""
        data = await self._fetch(f"/protocol/{protocol}")
        if data:
            return {
                "name": data.get("name"),
                "tvl": data.get("tvl"),
                "chain_tvls": data.get("chainTvls", {}),
            }
        return None
    
    async def get_yields(self, chain: str = "Ethereum") -> List[Dict]:
        """Get yield farming opportunities."""
        data = await self._fetch("/pools")
        if data and "data" in data:
            # Filter by chain and sort by APY
            pools = [
                {
                    "protocol": p.get("project"),
                    "symbol": p.get("symbol"),
                    "tvl": p.get("tvlUsd"),
                    "apy": p.get("apy"),
                    "apy_base": p.get("apyBase"),
                    "apy_reward": p.get("apyReward"),
                }
                for p in data["data"]
                if p.get("chain") == chain and p.get("tvlUsd", 0) > 1000000
            ]
            return sorted(pools, key=lambda x: x.get("apy", 0) or 0, reverse=True)[:20]
        return []
    
    async def get_protocols(self) -> List[Dict]:
        """Get list of all protocols."""
        data = await self._fetch("/protocols")
        if data:
            return [
                {
                    "name": p.get("name"),
                    "tvl": p.get("tvl"),
                    "category": p.get("category"),
                    "chains": p.get("chains", []),
                }
                for p in data[:50]  # Top 50 by TVL
            ]
        return []


# Tool registry
TOOLS = {
    "price_oracle": PriceOracleTool(),
    "uniswap": UniswapTool(),
    "aave": AaveTool(),
    "gas_estimator": GasEstimatorTool(),
    "defillama": DeFiLlamaTool(),
}


def get_tool(name: str) -> Optional[BaseTool]:
    """Get a tool by name."""
    return TOOLS.get(name)


async def execute_tool(name: str, **kwargs) -> Any:
    """Execute a tool by name."""
    tool = get_tool(name)
    if tool:
        return await tool.execute(**kwargs)
    raise ValueError(f"Unknown tool: {name}")
