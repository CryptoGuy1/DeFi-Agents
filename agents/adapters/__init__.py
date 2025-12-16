"""
Protocol Adapters
=================
Adapters for interacting with various DeFi protocols.
"""

from .base_adapter import (
    BaseProtocolAdapter,
    LendingAdapter,
    DEXAdapter,
    YieldAdapter,
    ProtocolPosition,
    SwapQuote,
)
from .aave_adapter import AaveV3Adapter
from .uniswap_adapter import UniswapV3Adapter
from .compound_adapter import CompoundV3Adapter
from .curve_adapter import CurveAdapter

__all__ = [
    # Base classes
    "BaseProtocolAdapter",
    "LendingAdapter",
    "DEXAdapter",
    "YieldAdapter",
    "ProtocolPosition",
    "SwapQuote",
    # Lending
    "AaveV3Adapter",
    "CompoundV3Adapter",
    # DEX / Yield
    "UniswapV3Adapter",
    "CurveAdapter",
]
