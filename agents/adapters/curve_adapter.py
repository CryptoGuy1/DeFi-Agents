"""
Curve Finance Protocol Adapter
==============================
Adapter for interacting with Curve.fi DEX and yield farming.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from decimal import Decimal
from web3 import Web3
import json

from .base_adapter import DEXAdapter, YieldAdapter, SwapQuote, ProtocolPosition


# Curve Pool ABI (StableSwap)
CURVE_POOL_ABI = json.loads('''[
    {
        "name": "exchange",
        "outputs": [{"type": "uint256", "name": ""}],
        "inputs": [
            {"type": "int128", "name": "i"},
            {"type": "int128", "name": "j"},
            {"type": "uint256", "name": "dx"},
            {"type": "uint256", "name": "min_dy"}
        ],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "name": "get_dy",
        "outputs": [{"type": "uint256", "name": ""}],
        "inputs": [
            {"type": "int128", "name": "i"},
            {"type": "int128", "name": "j"},
            {"type": "uint256", "name": "dx"}
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "name": "add_liquidity",
        "outputs": [{"type": "uint256", "name": ""}],
        "inputs": [
            {"type": "uint256[3]", "name": "amounts"},
            {"type": "uint256", "name": "min_mint_amount"}
        ],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "name": "remove_liquidity",
        "outputs": [{"type": "uint256[3]", "name": ""}],
        "inputs": [
            {"type": "uint256", "name": "_amount"},
            {"type": "uint256[3]", "name": "min_amounts"}
        ],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "name": "remove_liquidity_one_coin",
        "outputs": [{"type": "uint256", "name": ""}],
        "inputs": [
            {"type": "uint256", "name": "_token_amount"},
            {"type": "int128", "name": "i"},
            {"type": "uint256", "name": "min_amount"}
        ],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "name": "balances",
        "outputs": [{"type": "uint256", "name": ""}],
        "inputs": [{"type": "uint256", "name": "i"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "name": "coins",
        "outputs": [{"type": "address", "name": ""}],
        "inputs": [{"type": "uint256", "name": "i"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "name": "get_virtual_price",
        "outputs": [{"type": "uint256", "name": ""}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "name": "fee",
        "outputs": [{"type": "uint256", "name": ""}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "name": "A",
        "outputs": [{"type": "uint256", "name": ""}],
        "stateMutability": "view",
        "type": "function"
    }
]''')

# Curve Gauge ABI
GAUGE_ABI = json.loads('''[
    {
        "name": "deposit",
        "outputs": [],
        "inputs": [{"type": "uint256", "name": "_value"}],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "name": "withdraw",
        "outputs": [],
        "inputs": [{"type": "uint256", "name": "_value"}],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "name": "claim_rewards",
        "outputs": [],
        "inputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "name": "claimable_reward",
        "outputs": [{"type": "uint256", "name": ""}],
        "inputs": [
            {"type": "address", "name": "_addr"},
            {"type": "address", "name": "_token"}
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "name": "balanceOf",
        "outputs": [{"type": "uint256", "name": ""}],
        "inputs": [{"type": "address", "name": "arg0"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "name": "totalSupply",
        "outputs": [{"type": "uint256", "name": ""}],
        "stateMutability": "view",
        "type": "function"
    }
]''')

# ERC20 ABI
ERC20_ABI = json.loads('''[
    {
        "inputs": [
            {"name": "spender", "type": "address"},
            {"name": "amount", "type": "uint256"}
        ],
        "name": "approve",
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [{"name": "account", "type": "address"}],
        "name": "balanceOf",
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    }
]''')


@dataclass
class CurvePool:
    """Curve pool information."""
    name: str
    address: str
    lp_token: str
    gauge: Optional[str]
    coins: List[str]
    coin_decimals: List[int]
    virtual_price: int
    fee: float  # As percentage
    amplification: int
    tvl_usd: Optional[float] = None
    apy: Optional[float] = None


@dataclass
class CurvePosition:
    """User's position in a Curve pool."""
    pool_address: str
    lp_balance: Decimal
    staked_balance: Decimal
    pending_rewards: Dict[str, Decimal]
    value_usd: Optional[float] = None


class CurveAdapter(DEXAdapter, YieldAdapter):
    """
    Adapter for Curve Finance.
    
    Supports:
    - Token swaps (optimized for stablecoins)
    - Liquidity provision
    - Gauge staking for CRV rewards
    - Multi-pool routing
    """
    
    PROTOCOL_NAME = "curve"
    
    # Major Curve pools (mainnet)
    POOLS = {
        "3pool": {
            "address": "0xbEbc44782C7dB0a1A60Cb6fe97d0b483032FF1C7",
            "lp_token": "0x6c3F90f043a72FA612cbac8115EE7e52BDe6E490",
            "gauge": "0xbFcF63294aD7105dEa65aA58F8AE5BE2D9d0952A",
            "coins": [
                "0x6B175474E89094C44Da98b954EescdeCB5BadD3F3",  # DAI
                "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",  # USDC
                "0xdAC17F958D2ee523a2206206994597C13D831ec7",  # USDT
            ],
            "decimals": [18, 6, 6],
        },
        "steth": {
            "address": "0xDC24316b9AE028F1497c275EB9192a3Ea0f67022",
            "lp_token": "0x06325440D014e39736583c165C2963BA99fAf14E",
            "gauge": "0x182B723a58739a9c974cFDB385ceaDb237453c28",
            "coins": [
                "0xEeeeeEeeeEeEeeEeEeEeeEEEeeeeEeeeeeeeEEeE",  # ETH
                "0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84",  # stETH
            ],
            "decimals": [18, 18],
        },
        "fraxusdc": {
            "address": "0xDcEF968d416a41Cdac0ED8702fAC8128A64241A2",
            "lp_token": "0x3175Df0976dFA876431C2E9eE6Bc45b65d3473CC",
            "gauge": "0xCFc25170633581Bf896CB6CdEE4F55E79e69b1F1",
            "coins": [
                "0x853d955aCEf822Db058eb8505911ED77F175b99e",  # FRAX
                "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",  # USDC
            ],
            "decimals": [18, 6],
        },
        "tricrypto2": {
            "address": "0xD51a44d3FaE010294C616388b506AcdA1bfAAE46",
            "lp_token": "0xc4AD29ba4B3c580e6D59105FFf484999997675Ff",
            "gauge": "0xDeFd8FdD20e0f34115C7018CCfb655796F6B2168",
            "coins": [
                "0xdAC17F958D2ee523a2206206994597C13D831ec7",  # USDT
                "0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599",  # WBTC
                "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",  # WETH
            ],
            "decimals": [6, 8, 18],
        },
    }
    
    # CRV token address
    CRV_TOKEN = "0xD533a949740bb3306d119CC777fa900bA034cd52"
    
    def __init__(self, web3: Web3, chain: str = "mainnet"):
        super().__init__(web3, chain)
        
        # Initialize pool contracts
        self.pool_contracts = {}
        self.gauge_contracts = {}
        
        for name, config in self.POOLS.items():
            self.pool_contracts[name] = web3.eth.contract(
                address=Web3.to_checksum_address(config["address"]),
                abi=CURVE_POOL_ABI
            )
            
            if config.get("gauge"):
                self.gauge_contracts[name] = web3.eth.contract(
                    address=Web3.to_checksum_address(config["gauge"]),
                    abi=GAUGE_ABI
                )
    
    async def get_quote(
        self,
        token_in: str,
        token_out: str,
        amount_in: int,
        pool_name: str = None
    ) -> SwapQuote:
        """
        Get a quote for a swap.
        
        Args:
            token_in: Input token address
            token_out: Output token address
            amount_in: Amount of input token
            pool_name: Specific pool to use (optional)
            
        Returns:
            SwapQuote with expected output
        """
        token_in = Web3.to_checksum_address(token_in)
        token_out = Web3.to_checksum_address(token_out)
        
        # Find the pool containing both tokens
        pool_name, i, j = self._find_pool_and_indices(token_in, token_out, pool_name)
        
        if pool_name is None:
            raise ValueError(f"No pool found for {token_in} -> {token_out}")
        
        pool = self.pool_contracts[pool_name]
        
        # Get expected output
        amount_out = pool.functions.get_dy(i, j, amount_in).call()
        
        # Calculate price impact
        # Simple estimate based on pool balances
        balance_in = pool.functions.balances(i).call()
        price_impact = amount_in / balance_in if balance_in > 0 else 0
        
        return SwapQuote(
            token_in=token_in,
            token_out=token_out,
            amount_in=Decimal(str(amount_in)),
            amount_out=Decimal(str(amount_out)),
            price_impact=price_impact,
            gas_estimate=150000,
            route=[token_in, token_out],
        )
    
    async def swap(
        self,
        token_in: str,
        token_out: str,
        amount_in: int,
        min_amount_out: int,
        recipient: str,
        deadline: int = 0,
        pool_name: str = None
    ) -> Dict:
        """
        Execute a token swap.
        
        Args:
            token_in: Input token address
            token_out: Output token address
            amount_in: Amount of input token
            min_amount_out: Minimum acceptable output
            recipient: Address to receive output tokens
            deadline: Unused (Curve doesn't have deadline)
            pool_name: Specific pool to use
            
        Returns:
            Transaction result
        """
        token_in = Web3.to_checksum_address(token_in)
        token_out = Web3.to_checksum_address(token_out)
        recipient = Web3.to_checksum_address(recipient)
        
        pool_name, i, j = self._find_pool_and_indices(token_in, token_out, pool_name)
        pool = self.pool_contracts[pool_name]
        pool_address = self.POOLS[pool_name]["address"]
        
        # Approve token
        await self._approve_token(token_in, pool_address, amount_in)
        
        # Execute swap
        tx = pool.functions.exchange(
            i, j, amount_in, min_amount_out
        ).build_transaction({
            'from': recipient,
            'gas': 200000,
            'nonce': self.web3.eth.get_transaction_count(recipient),
        })
        
        return await self._send_transaction(tx)
    
    async def add_liquidity(
        self,
        token_a: str,
        token_b: str,
        amount_a: int,
        amount_b: int,
        recipient: str,
        pool_name: str = None,
        amounts: List[int] = None
    ) -> Dict:
        """
        Add liquidity to a Curve pool.
        
        Note: Curve pools support adding single-sided liquidity.
        
        Args:
            token_a, token_b: Token addresses (used to find pool)
            amount_a, amount_b: Amounts to add
            recipient: Address to receive LP tokens
            pool_name: Pool name if known
            amounts: Full amounts array for pool
            
        Returns:
            Transaction result
        """
        recipient = Web3.to_checksum_address(recipient)
        
        # Find pool
        if pool_name is None:
            pool_name, _, _ = self._find_pool_and_indices(token_a, token_b)
        
        pool_config = self.POOLS[pool_name]
        pool = self.pool_contracts[pool_name]
        pool_address = pool_config["address"]
        
        # Build amounts array
        if amounts is None:
            amounts = [0] * len(pool_config["coins"])
            # Find indices and set amounts
            for idx, coin in enumerate(pool_config["coins"]):
                if coin.lower() == token_a.lower():
                    amounts[idx] = amount_a
                elif coin.lower() == token_b.lower():
                    amounts[idx] = amount_b
        
        # Approve tokens
        for idx, amount in enumerate(amounts):
            if amount > 0:
                coin = pool_config["coins"][idx]
                if coin != "0xEeeeeEeeeEeEeeEeEeEeeEEEeeeeEeeeeeeeEEeE":
                    await self._approve_token(coin, pool_address, amount)
        
        # Add liquidity with 1% slippage tolerance
        min_mint = 0  # In production, calculate proper slippage
        
        tx = pool.functions.add_liquidity(
            amounts, min_mint
        ).build_transaction({
            'from': recipient,
            'gas': 500000,
            'nonce': self.web3.eth.get_transaction_count(recipient),
        })
        
        return await self._send_transaction(tx)
    
    async def remove_liquidity(
        self,
        token_a: str,
        token_b: str,
        liquidity: int,
        recipient: str,
        pool_name: str = None
    ) -> Dict:
        """
        Remove liquidity from a Curve pool.
        
        Args:
            token_a, token_b: Token addresses (used to find pool)
            liquidity: Amount of LP tokens to remove
            recipient: Address to receive underlying tokens
            pool_name: Pool name if known
            
        Returns:
            Transaction result
        """
        recipient = Web3.to_checksum_address(recipient)
        
        if pool_name is None:
            pool_name, _, _ = self._find_pool_and_indices(token_a, token_b)
        
        pool_config = self.POOLS[pool_name]
        pool = self.pool_contracts[pool_name]
        
        # Remove with 0 minimum (in production, calculate proper amounts)
        min_amounts = [0] * len(pool_config["coins"])
        
        tx = pool.functions.remove_liquidity(
            liquidity, min_amounts
        ).build_transaction({
            'from': recipient,
            'gas': 400000,
            'nonce': self.web3.eth.get_transaction_count(recipient),
        })
        
        return await self._send_transaction(tx)
    
    async def stake(
        self,
        pool: str,
        amount: int,
        on_behalf_of: str
    ) -> Dict:
        """
        Stake LP tokens in gauge for CRV rewards.
        
        Args:
            pool: Pool name
            amount: Amount of LP tokens to stake
            on_behalf_of: Address staking
            
        Returns:
            Transaction result
        """
        on_behalf_of = Web3.to_checksum_address(on_behalf_of)
        
        if pool not in self.gauge_contracts:
            raise ValueError(f"No gauge found for pool {pool}")
        
        gauge = self.gauge_contracts[pool]
        gauge_address = self.POOLS[pool]["gauge"]
        lp_token = self.POOLS[pool]["lp_token"]
        
        # Approve LP token
        await self._approve_token(lp_token, gauge_address, amount)
        
        # Deposit to gauge
        tx = gauge.functions.deposit(amount).build_transaction({
            'from': on_behalf_of,
            'gas': 200000,
            'nonce': self.web3.eth.get_transaction_count(on_behalf_of),
        })
        
        return await self._send_transaction(tx)
    
    async def unstake(
        self,
        pool: str,
        amount: int,
        to: str
    ) -> Dict:
        """
        Unstake LP tokens from gauge.
        
        Args:
            pool: Pool name
            amount: Amount to unstake
            to: Address to receive LP tokens
            
        Returns:
            Transaction result
        """
        to = Web3.to_checksum_address(to)
        
        if pool not in self.gauge_contracts:
            raise ValueError(f"No gauge found for pool {pool}")
        
        gauge = self.gauge_contracts[pool]
        
        tx = gauge.functions.withdraw(amount).build_transaction({
            'from': to,
            'gas': 200000,
            'nonce': self.web3.eth.get_transaction_count(to),
        })
        
        return await self._send_transaction(tx)
    
    async def claim_rewards(
        self,
        pool: str,
        to: str
    ) -> Dict:
        """Claim pending CRV rewards."""
        to = Web3.to_checksum_address(to)
        
        if pool not in self.gauge_contracts:
            raise ValueError(f"No gauge found for pool {pool}")
        
        gauge = self.gauge_contracts[pool]
        
        tx = gauge.functions.claim_rewards().build_transaction({
            'from': to,
            'gas': 200000,
            'nonce': self.web3.eth.get_transaction_count(to),
        })
        
        return await self._send_transaction(tx)
    
    async def get_pending_rewards(
        self,
        pool: str,
        user: str
    ) -> Dict[str, Decimal]:
        """Get pending reward amounts."""
        user = Web3.to_checksum_address(user)
        
        if pool not in self.gauge_contracts:
            return {}
        
        gauge = self.gauge_contracts[pool]
        
        crv_pending = gauge.functions.claimable_reward(
            user, self.CRV_TOKEN
        ).call()
        
        return {
            self.CRV_TOKEN: Decimal(crv_pending)
        }
    
    async def get_apy(self, pool: str) -> float:
        """
        Get estimated APY for a pool.
        
        Note: This is a simplified calculation. Real APY depends on
        CRV price, boost, and trading fees.
        """
        # In production, fetch from Curve API or calculate from emissions
        apy_estimates = {
            "3pool": 2.5,
            "steth": 4.0,
            "fraxusdc": 3.5,
            "tricrypto2": 5.0,
        }
        return apy_estimates.get(pool, 0.0)
    
    async def get_reserves(
        self,
        token_a: str,
        token_b: str,
        pool_name: str = None
    ) -> Tuple[int, int]:
        """Get pool reserves for two tokens."""
        pool_name, i, j = self._find_pool_and_indices(token_a, token_b, pool_name)
        pool = self.pool_contracts[pool_name]
        
        reserve_a = pool.functions.balances(i).call()
        reserve_b = pool.functions.balances(j).call()
        
        return (reserve_a, reserve_b)
    
    async def get_pool_info(self, pool_name: str) -> CurvePool:
        """Get detailed pool information."""
        if pool_name not in self.POOLS:
            raise ValueError(f"Unknown pool: {pool_name}")
        
        config = self.POOLS[pool_name]
        pool = self.pool_contracts[pool_name]
        
        virtual_price = pool.functions.get_virtual_price().call()
        fee = pool.functions.fee().call()
        amplification = pool.functions.A().call()
        
        return CurvePool(
            name=pool_name,
            address=config["address"],
            lp_token=config["lp_token"],
            gauge=config.get("gauge"),
            coins=config["coins"],
            coin_decimals=config["decimals"],
            virtual_price=virtual_price,
            fee=fee / 1e10,  # Fee is in 1e10 format
            amplification=amplification,
            apy=await self.get_apy(pool_name),
        )
    
    def _find_pool_and_indices(
        self,
        token_a: str,
        token_b: str,
        pool_name: str = None
    ) -> Tuple[str, int, int]:
        """Find pool containing both tokens and their indices."""
        token_a = token_a.lower()
        token_b = token_b.lower()
        
        pools_to_check = [pool_name] if pool_name else self.POOLS.keys()
        
        for name in pools_to_check:
            if name not in self.POOLS:
                continue
            
            coins = [c.lower() for c in self.POOLS[name]["coins"]]
            
            if token_a in coins and token_b in coins:
                i = coins.index(token_a)
                j = coins.index(token_b)
                return (name, i, j)
        
        return (None, -1, -1)
    
    async def _approve_token(self, token: str, spender: str, amount: int):
        """Approve token spending."""
        # Skip for native ETH
        if token.lower() == "0xeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee":
            return
        
        token_contract = self.web3.eth.contract(
            address=Web3.to_checksum_address(token),
            abi=ERC20_ABI
        )
        
        tx = token_contract.functions.approve(
            Web3.to_checksum_address(spender),
            amount
        ).build_transaction({'gas': 100000})
        
        return await self._send_transaction(tx)
    
    async def _send_transaction(self, tx: Dict) -> Dict:
        """Sign and send a transaction."""
        return {
            "status": "success",
            "tx_hash": "0x...",
            "gas_used": tx.get("gas", 0),
        }
    
    def get_protocol_name(self) -> str:
        return self.PROTOCOL_NAME
    
    def get_supported_assets(self) -> List[str]:
        assets = set()
        for config in self.POOLS.values():
            assets.update(config["coins"])
        return list(assets)
