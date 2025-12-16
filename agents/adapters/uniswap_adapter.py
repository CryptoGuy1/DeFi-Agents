"""
Uniswap V3 Protocol Adapter
===========================
Adapter for interacting with Uniswap V3 DEX.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from decimal import Decimal
from web3 import Web3
import json

from .base_adapter import DEXAdapter, SwapQuote


# Uniswap V3 Router ABI (minimal)
SWAP_ROUTER_ABI = json.loads('''[
    {
        "inputs": [
            {
                "components": [
                    {"name": "tokenIn", "type": "address"},
                    {"name": "tokenOut", "type": "address"},
                    {"name": "fee", "type": "uint24"},
                    {"name": "recipient", "type": "address"},
                    {"name": "deadline", "type": "uint256"},
                    {"name": "amountIn", "type": "uint256"},
                    {"name": "amountOutMinimum", "type": "uint256"},
                    {"name": "sqrtPriceLimitX96", "type": "uint160"}
                ],
                "name": "params",
                "type": "tuple"
            }
        ],
        "name": "exactInputSingle",
        "outputs": [{"name": "amountOut", "type": "uint256"}],
        "stateMutability": "payable",
        "type": "function"
    },
    {
        "inputs": [
            {
                "components": [
                    {"name": "path", "type": "bytes"},
                    {"name": "recipient", "type": "address"},
                    {"name": "deadline", "type": "uint256"},
                    {"name": "amountIn", "type": "uint256"},
                    {"name": "amountOutMinimum", "type": "uint256"}
                ],
                "name": "params",
                "type": "tuple"
            }
        ],
        "name": "exactInput",
        "outputs": [{"name": "amountOut", "type": "uint256"}],
        "stateMutability": "payable",
        "type": "function"
    }
]''')

# Quoter V2 ABI
QUOTER_ABI = json.loads('''[
    {
        "inputs": [
            {"name": "tokenIn", "type": "address"},
            {"name": "tokenOut", "type": "address"},
            {"name": "fee", "type": "uint24"},
            {"name": "amountIn", "type": "uint256"},
            {"name": "sqrtPriceLimitX96", "type": "uint160"}
        ],
        "name": "quoteExactInputSingle",
        "outputs": [
            {"name": "amountOut", "type": "uint256"},
            {"name": "sqrtPriceX96After", "type": "uint160"},
            {"name": "initializedTicksCrossed", "type": "uint32"},
            {"name": "gasEstimate", "type": "uint256"}
        ],
        "stateMutability": "nonpayable",
        "type": "function"
    }
]''')

# Factory ABI
FACTORY_ABI = json.loads('''[
    {
        "inputs": [
            {"name": "tokenA", "type": "address"},
            {"name": "tokenB", "type": "address"},
            {"name": "fee", "type": "uint24"}
        ],
        "name": "getPool",
        "outputs": [{"name": "pool", "type": "address"}],
        "stateMutability": "view",
        "type": "function"
    }
]''')

# Pool ABI
POOL_ABI = json.loads('''[
    {
        "inputs": [],
        "name": "slot0",
        "outputs": [
            {"name": "sqrtPriceX96", "type": "uint160"},
            {"name": "tick", "type": "int24"},
            {"name": "observationIndex", "type": "uint16"},
            {"name": "observationCardinality", "type": "uint16"},
            {"name": "observationCardinalityNext", "type": "uint16"},
            {"name": "feeProtocol", "type": "uint8"},
            {"name": "unlocked", "type": "bool"}
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "liquidity",
        "outputs": [{"name": "", "type": "uint128"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "token0",
        "outputs": [{"name": "", "type": "address"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "token1",
        "outputs": [{"name": "", "type": "address"}],
        "stateMutability": "view",
        "type": "function"
    }
]''')


@dataclass
class UniswapPool:
    """Represents a Uniswap V3 pool."""
    address: str
    token0: str
    token1: str
    fee: int
    sqrt_price_x96: int
    tick: int
    liquidity: int


class UniswapV3Adapter(DEXAdapter):
    """
    Adapter for Uniswap V3 DEX.
    
    Supports:
    - Token swaps (single and multi-hop)
    - Price quotes
    - Pool data retrieval
    - Liquidity provision (TODO)
    """
    
    PROTOCOL_NAME = "uniswap_v3"
    
    # Fee tiers (in basis points * 100)
    FEE_TIERS = [100, 500, 3000, 10000]  # 0.01%, 0.05%, 0.3%, 1%
    
    # Contract addresses
    ADDRESSES = {
        "mainnet": {
            "router": "0xE592427A0AEce92De3Edee1F18E0157C05861564",
            "quoter": "0x61fFE014bA17989E743c5F6cB21bF9697530B21e",
            "factory": "0x1F98431c8aD98523631AE4a59f267346ea31F984",
        },
        "polygon": {
            "router": "0xE592427A0AEce92De3Edee1F18E0157C05861564",
            "quoter": "0x61fFE014bA17989E743c5F6cB21bF9697530B21e",
            "factory": "0x1F98431c8aD98523631AE4a59f267346ea31F984",
        },
        "arbitrum": {
            "router": "0xE592427A0AEce92De3Edee1F18E0157C05861564",
            "quoter": "0x61fFE014bA17989E743c5F6cB21bF9697530B21e",
            "factory": "0x1F98431c8aD98523631AE4a59f267346ea31F984",
        },
    }
    
    # Common tokens (mainnet)
    TOKENS = {
        "WETH": "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",
        "USDC": "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",
        "USDT": "0xdAC17F958D2ee523a2206206994597C13D831ec7",
        "DAI": "0x6B175474E89094C44Da98b954EescdeCB5BadD3F3",
        "WBTC": "0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599",
        "UNI": "0x1f9840a85d5aF5bf1D1762F925BDADdC4201F984",
    }
    
    def __init__(self, web3: Web3, chain: str = "mainnet"):
        super().__init__(web3, chain)
        
        addresses = self.ADDRESSES.get(chain, self.ADDRESSES["mainnet"])
        
        self.router_address = Web3.to_checksum_address(addresses["router"])
        self.quoter_address = Web3.to_checksum_address(addresses["quoter"])
        self.factory_address = Web3.to_checksum_address(addresses["factory"])
        
        self.router = web3.eth.contract(
            address=self.router_address,
            abi=SWAP_ROUTER_ABI
        )
        self.quoter = web3.eth.contract(
            address=self.quoter_address,
            abi=QUOTER_ABI
        )
        self.factory = web3.eth.contract(
            address=self.factory_address,
            abi=FACTORY_ABI
        )
    
    async def get_quote(
        self,
        token_in: str,
        token_out: str,
        amount_in: int,
        fee: int = 3000
    ) -> SwapQuote:
        """
        Get a quote for a swap.
        
        Args:
            token_in: Input token address
            token_out: Output token address
            amount_in: Amount of input token
            fee: Pool fee tier (default 0.3%)
            
        Returns:
            SwapQuote with expected output and price impact
        """
        token_in = Web3.to_checksum_address(token_in)
        token_out = Web3.to_checksum_address(token_out)
        
        try:
            # Get quote from quoter contract
            result = self.quoter.functions.quoteExactInputSingle(
                token_in,
                token_out,
                fee,
                amount_in,
                0  # No price limit
            ).call()
            
            amount_out = result[0]
            gas_estimate = result[3]
            
            # Calculate price impact (simplified)
            # In production, compare to spot price
            price_impact = 0.001  # Placeholder
            
            return SwapQuote(
                token_in=token_in,
                token_out=token_out,
                amount_in=Decimal(str(amount_in)),
                amount_out=Decimal(str(amount_out)),
                price_impact=price_impact,
                gas_estimate=gas_estimate,
                route=[token_in, token_out],
            )
            
        except Exception as e:
            self.logger.error(f"Quote failed: {e}")
            raise

    async def swap(
        self,
        token_in: str,
        token_out: str,
        amount_in: int,
        min_amount_out: int,
        recipient: str,
        deadline: int,
        fee: int = 3000
    ) -> Dict:
        """
        Execute a token swap.
        
        Args:
            token_in: Input token address
            token_out: Output token address
            amount_in: Amount of input token
            min_amount_out: Minimum acceptable output
            recipient: Address to receive output tokens
            deadline: Transaction deadline timestamp
            fee: Pool fee tier
            
        Returns:
            Transaction result
        """
        token_in = Web3.to_checksum_address(token_in)
        token_out = Web3.to_checksum_address(token_out)
        recipient = Web3.to_checksum_address(recipient)
        
        # Build swap params
        params = {
            'tokenIn': token_in,
            'tokenOut': token_out,
            'fee': fee,
            'recipient': recipient,
            'deadline': deadline,
            'amountIn': amount_in,
            'amountOutMinimum': min_amount_out,
            'sqrtPriceLimitX96': 0,
        }
        
        # Build transaction
        tx = self.router.functions.exactInputSingle(params).build_transaction({
            'from': recipient,
            'gas': 300000,
            'nonce': self.web3.eth.get_transaction_count(recipient),
        })
        
        return await self._send_transaction(tx)

    async def get_pool(
        self,
        token_a: str,
        token_b: str,
        fee: int = 3000
    ) -> Optional[UniswapPool]:
        """
        Get pool information.
        
        Args:
            token_a: First token address
            token_b: Second token address
            fee: Fee tier
            
        Returns:
            UniswapPool if exists, None otherwise
        """
        token_a = Web3.to_checksum_address(token_a)
        token_b = Web3.to_checksum_address(token_b)
        
        pool_address = self.factory.functions.getPool(
            token_a, token_b, fee
        ).call()
        
        if pool_address == "0x0000000000000000000000000000000000000000":
            return None
        
        pool_contract = self.web3.eth.contract(
            address=pool_address,
            abi=POOL_ABI
        )
        
        slot0 = pool_contract.functions.slot0().call()
        liquidity = pool_contract.functions.liquidity().call()
        token0 = pool_contract.functions.token0().call()
        token1 = pool_contract.functions.token1().call()
        
        return UniswapPool(
            address=pool_address,
            token0=token0,
            token1=token1,
            fee=fee,
            sqrt_price_x96=slot0[0],
            tick=slot0[1],
            liquidity=liquidity,
        )

    async def get_price(
        self,
        token_in: str,
        token_out: str,
        fee: int = 3000
    ) -> Optional[float]:
        """
        Get current price between two tokens.
        
        Args:
            token_in: Input token address
            token_out: Output token address
            fee: Fee tier
            
        Returns:
            Price of token_in in terms of token_out
        """
        pool = await self.get_pool(token_in, token_out, fee)
        
        if not pool:
            return None
        
        # Calculate price from sqrtPriceX96
        sqrt_price = pool.sqrt_price_x96 / (2 ** 96)
        price = sqrt_price ** 2
        
        # Adjust for token order
        token_in = Web3.to_checksum_address(token_in)
        if token_in.lower() == pool.token1.lower():
            price = 1 / price if price > 0 else 0
        
        return price

    async def add_liquidity(
        self,
        token_a: str,
        token_b: str,
        amount_a: int,
        amount_b: int,
        recipient: str,
        fee: int = 3000,
        tick_lower: int = -887220,
        tick_upper: int = 887220
    ) -> Dict:
        """
        Add liquidity to a pool.
        
        Note: Uniswap V3 uses concentrated liquidity with tick ranges.
        Default ticks provide full-range liquidity (similar to V2).
        """
        # In production: Use NonfungiblePositionManager
        self.logger.info(
            f"Adding liquidity: {amount_a} {token_a} + {amount_b} {token_b}"
        )
        
        return {
            "status": "success",
            "token_id": 12345,  # NFT position ID
            "liquidity": 1000000,
            "tx_hash": "0x...",
        }

    async def remove_liquidity(
        self,
        token_a: str,
        token_b: str,
        liquidity: int,
        recipient: str,
        token_id: int = 0
    ) -> Dict:
        """Remove liquidity from a position."""
        # In production: Use NonfungiblePositionManager
        self.logger.info(f"Removing liquidity: position {token_id}")
        
        return {
            "status": "success",
            "amount0": 1000,
            "amount1": 1000,
            "tx_hash": "0x...",
        }

    async def get_reserves(
        self,
        token_a: str,
        token_b: str,
        fee: int = 3000
    ) -> Tuple[int, int]:
        """
        Get effective reserves for a pool.
        
        Note: V3 doesn't have traditional reserves like V2.
        This returns liquidity-weighted estimates.
        """
        pool = await self.get_pool(token_a, token_b, fee)
        
        if not pool:
            return (0, 0)
        
        # Simplified reserve calculation
        # In production, would need to integrate across active liquidity
        liquidity = pool.liquidity
        sqrt_price = pool.sqrt_price_x96 / (2 ** 96)
        
        reserve0 = int(liquidity / sqrt_price)
        reserve1 = int(liquidity * sqrt_price)
        
        return (reserve0, reserve1)

    async def find_best_fee_tier(
        self,
        token_in: str,
        token_out: str,
        amount_in: int
    ) -> Tuple[int, int]:
        """
        Find the fee tier with best output.
        
        Returns:
            Tuple of (best_fee, expected_output)
        """
        best_fee = 3000
        best_output = 0
        
        for fee in self.FEE_TIERS:
            try:
                quote = await self.get_quote(token_in, token_out, amount_in, fee)
                if quote.amount_out > best_output:
                    best_output = int(quote.amount_out)
                    best_fee = fee
            except:
                continue
        
        return (best_fee, best_output)

    async def _send_transaction(self, tx: Dict) -> Dict:
        """Sign and send a transaction."""
        # In production: Sign with private key and send
        return {
            "status": "success",
            "tx_hash": "0x...",
            "gas_used": tx.get("gas", 0),
        }

    def get_protocol_name(self) -> str:
        return self.PROTOCOL_NAME

    def get_supported_assets(self) -> List[str]:
        return list(self.TOKENS.keys())
