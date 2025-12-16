"""
Base Protocol Adapter
=====================
Abstract base class for DeFi protocol adapters.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from decimal import Decimal
from web3 import Web3
from loguru import logger


@dataclass
class ProtocolPosition:
    """Represents a position in a protocol."""
    protocol: str
    asset: str
    position_type: str  # "supply", "borrow", "lp", "stake"
    amount: Decimal
    value_usd: Decimal
    apy: Optional[float] = None
    health_factor: Optional[float] = None
    rewards_pending: Optional[Decimal] = None
    metadata: Optional[Dict] = None


@dataclass
class SwapQuote:
    """Quote for a token swap."""
    token_in: str
    token_out: str
    amount_in: Decimal
    amount_out: Decimal
    price_impact: float
    gas_estimate: int
    route: List[str]


class BaseProtocolAdapter(ABC):
    """
    Abstract base class for protocol adapters.
    
    All protocol-specific adapters should inherit from this class
    and implement the required methods.
    """
    
    PROTOCOL_NAME: str = "base"
    
    def __init__(self, web3: Web3, chain: str = "mainnet"):
        self.web3 = web3
        self.chain = chain
        self.logger = logger.bind(protocol=self.PROTOCOL_NAME)
        
    @abstractmethod
    def get_protocol_name(self) -> str:
        """Get the protocol name."""
        pass
    
    @abstractmethod
    def get_supported_assets(self) -> List[str]:
        """Get list of supported assets."""
        pass
    
    async def is_healthy(self) -> bool:
        """Check if the protocol is operational."""
        try:
            # Basic health check - can connect and get block number
            block = self.web3.eth.block_number
            return block > 0
        except Exception as e:
            self.logger.error(f"Health check failed: {e}")
            return False
    
    async def get_tvl(self) -> Decimal:
        """Get total value locked in the protocol."""
        # Override in subclass with actual implementation
        return Decimal(0)
    
    async def get_position(self, user: str, asset: str) -> Optional[ProtocolPosition]:
        """Get user's position for a specific asset."""
        # Override in subclass
        return None
    
    async def get_all_positions(self, user: str) -> List[ProtocolPosition]:
        """Get all user positions in the protocol."""
        # Override in subclass
        return []
    
    def encode_calldata(self, function_name: str, *args) -> bytes:
        """Encode function calldata for direct contract calls."""
        # Override in subclass with contract-specific encoding
        return b""
    
    async def simulate_transaction(self, tx: Dict) -> Tuple[bool, str]:
        """Simulate a transaction before execution."""
        try:
            # Use eth_call to simulate
            result = self.web3.eth.call(tx)
            return True, result.hex()
        except Exception as e:
            return False, str(e)
    
    def get_gas_estimate(self, function_name: str) -> int:
        """Get estimated gas for a function call."""
        # Default estimates, override in subclass
        gas_estimates = {
            "supply": 250000,
            "withdraw": 200000,
            "borrow": 350000,
            "repay": 250000,
            "swap": 200000,
            "add_liquidity": 300000,
            "remove_liquidity": 250000,
        }
        return gas_estimates.get(function_name, 200000)


class LendingAdapter(BaseProtocolAdapter):
    """Base class for lending protocol adapters."""
    
    @abstractmethod
    async def supply(self, asset: str, amount: int, on_behalf_of: str) -> Dict:
        """Supply assets to the protocol."""
        pass
    
    @abstractmethod
    async def withdraw(self, asset: str, amount: int, to: str) -> Dict:
        """Withdraw assets from the protocol."""
        pass
    
    @abstractmethod
    async def borrow(self, asset: str, amount: int, on_behalf_of: str) -> Dict:
        """Borrow assets from the protocol."""
        pass
    
    @abstractmethod
    async def repay(self, asset: str, amount: int, on_behalf_of: str) -> Dict:
        """Repay borrowed assets."""
        pass
    
    @abstractmethod
    async def get_health_factor(self, user: str) -> float:
        """Get user's health factor."""
        pass
    
    @abstractmethod
    async def get_supply_apy(self, asset: str) -> float:
        """Get current supply APY."""
        pass
    
    @abstractmethod
    async def get_borrow_apy(self, asset: str) -> float:
        """Get current borrow APY."""
        pass


class DEXAdapter(BaseProtocolAdapter):
    """Base class for DEX adapters."""
    
    @abstractmethod
    async def get_quote(
        self,
        token_in: str,
        token_out: str,
        amount_in: int
    ) -> SwapQuote:
        """Get a quote for a swap."""
        pass
    
    @abstractmethod
    async def swap(
        self,
        token_in: str,
        token_out: str,
        amount_in: int,
        min_amount_out: int,
        recipient: str,
        deadline: int
    ) -> Dict:
        """Execute a token swap."""
        pass
    
    @abstractmethod
    async def add_liquidity(
        self,
        token_a: str,
        token_b: str,
        amount_a: int,
        amount_b: int,
        recipient: str
    ) -> Dict:
        """Add liquidity to a pool."""
        pass
    
    @abstractmethod
    async def remove_liquidity(
        self,
        token_a: str,
        token_b: str,
        liquidity: int,
        recipient: str
    ) -> Dict:
        """Remove liquidity from a pool."""
        pass
    
    @abstractmethod
    async def get_reserves(self, token_a: str, token_b: str) -> Tuple[int, int]:
        """Get pool reserves."""
        pass


class YieldAdapter(BaseProtocolAdapter):
    """Base class for yield farming adapters."""
    
    @abstractmethod
    async def stake(self, pool: str, amount: int, on_behalf_of: str) -> Dict:
        """Stake tokens in a yield farm."""
        pass
    
    @abstractmethod
    async def unstake(self, pool: str, amount: int, to: str) -> Dict:
        """Unstake tokens from a yield farm."""
        pass
    
    @abstractmethod
    async def claim_rewards(self, pool: str, to: str) -> Dict:
        """Claim pending rewards."""
        pass
    
    @abstractmethod
    async def get_pending_rewards(self, pool: str, user: str) -> Dict[str, Decimal]:
        """Get pending reward amounts."""
        pass
    
    @abstractmethod
    async def get_apy(self, pool: str) -> float:
        """Get current APY for a pool."""
        pass
