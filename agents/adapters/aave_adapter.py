"""
Aave V3 Protocol Adapter
========================
Adapter for interacting with Aave V3 lending protocol.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from decimal import Decimal
from web3 import Web3
from eth_account import Account
import json

from .base_adapter import BaseProtocolAdapter, ProtocolPosition


# Aave V3 Pool ABI (minimal)
AAVE_POOL_ABI = json.loads('''[
    {
        "inputs": [
            {"name": "asset", "type": "address"},
            {"name": "amount", "type": "uint256"},
            {"name": "onBehalfOf", "type": "address"},
            {"name": "referralCode", "type": "uint16"}
        ],
        "name": "supply",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "asset", "type": "address"},
            {"name": "amount", "type": "uint256"},
            {"name": "to", "type": "address"}
        ],
        "name": "withdraw",
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "asset", "type": "address"},
            {"name": "amount", "type": "uint256"},
            {"name": "interestRateMode", "type": "uint256"},
            {"name": "referralCode", "type": "uint16"},
            {"name": "onBehalfOf", "type": "address"}
        ],
        "name": "borrow",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "asset", "type": "address"},
            {"name": "amount", "type": "uint256"},
            {"name": "interestRateMode", "type": "uint256"},
            {"name": "onBehalfOf", "type": "address"}
        ],
        "name": "repay",
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [{"name": "user", "type": "address"}],
        "name": "getUserAccountData",
        "outputs": [
            {"name": "totalCollateralBase", "type": "uint256"},
            {"name": "totalDebtBase", "type": "uint256"},
            {"name": "availableBorrowsBase", "type": "uint256"},
            {"name": "currentLiquidationThreshold", "type": "uint256"},
            {"name": "ltv", "type": "uint256"},
            {"name": "healthFactor", "type": "uint256"}
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"name": "asset", "type": "address"}],
        "name": "getReserveData",
        "outputs": [
            {
                "components": [
                    {"name": "configuration", "type": "uint256"},
                    {"name": "liquidityIndex", "type": "uint128"},
                    {"name": "currentLiquidityRate", "type": "uint128"},
                    {"name": "variableBorrowIndex", "type": "uint128"},
                    {"name": "currentVariableBorrowRate", "type": "uint128"},
                    {"name": "currentStableBorrowRate", "type": "uint128"},
                    {"name": "lastUpdateTimestamp", "type": "uint40"},
                    {"name": "id", "type": "uint16"},
                    {"name": "aTokenAddress", "type": "address"},
                    {"name": "stableDebtTokenAddress", "type": "address"},
                    {"name": "variableDebtTokenAddress", "type": "address"},
                    {"name": "interestRateStrategyAddress", "type": "address"},
                    {"name": "accruedToTreasury", "type": "uint128"},
                    {"name": "unbacked", "type": "uint128"},
                    {"name": "isolationModeTotalDebt", "type": "uint128"}
                ],
                "name": "",
                "type": "tuple"
            }
        ],
        "stateMutability": "view",
        "type": "function"
    }
]''')

# ERC20 ABI for approvals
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
class AaveReserveData:
    """Aave reserve (market) data."""
    asset: str
    supply_apy: float
    borrow_apy_variable: float
    borrow_apy_stable: float
    liquidity_index: int
    a_token_address: str
    total_supply: Decimal
    total_borrows: Decimal
    utilization_rate: float


class AaveV3Adapter(BaseProtocolAdapter):
    """
    Adapter for Aave V3 lending protocol.
    
    Supports:
    - Supply/withdraw collateral
    - Borrow/repay debt
    - Health factor monitoring
    - APY retrieval
    """
    
    PROTOCOL_NAME = "aave_v3"
    
    # Mainnet addresses
    ADDRESSES = {
        "mainnet": {
            "pool": "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2",
            "pool_data_provider": "0x7B4EB56E7CD4b454BA8ff71E4518426369a138a3",
            "oracle": "0x54586bE62E3c3580375aE3723C145253060Ca0C2",
        },
        "polygon": {
            "pool": "0x794a61358D6845594F94dc1DB02A252b5b4814aD",
            "pool_data_provider": "0x69FA688f1Dc47d4B5d8029D5a35FB7a548310654",
            "oracle": "0xb023e699F5a33916Ea823A16485e259257cA8Bd1",
        },
        "arbitrum": {
            "pool": "0x794a61358D6845594F94dc1DB02A252b5b4814aD",
            "pool_data_provider": "0x69FA688f1Dc47d4B5d8029D5a35FB7a548310654",
            "oracle": "0xb56c2F0B653B2e0b10C9b928C8580Ac5Df02C7C7",
        },
    }
    
    # Common asset addresses (mainnet)
    ASSETS = {
        "USDC": "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",
        "USDT": "0xdAC17F958D2ee523a2206206994597C13D831ec7",
        "DAI": "0x6B175474E89094C44Da98b954EescdeCB5BadD3F3",
        "WETH": "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",
        "WBTC": "0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599",
    }
    
    def __init__(self, web3: Web3, chain: str = "mainnet"):
        super().__init__(web3, chain)
        
        addresses = self.ADDRESSES.get(chain, self.ADDRESSES["mainnet"])
        self.pool_address = Web3.to_checksum_address(addresses["pool"])
        self.pool_contract = web3.eth.contract(
            address=self.pool_address,
            abi=AAVE_POOL_ABI
        )
        
    async def supply(
        self,
        asset: str,
        amount: int,
        on_behalf_of: str,
        referral_code: int = 0
    ) -> Dict:
        """
        Supply assets to Aave.
        
        Args:
            asset: Asset address to supply
            amount: Amount in asset's smallest unit
            on_behalf_of: Address to receive aTokens
            referral_code: Optional referral code
            
        Returns:
            Transaction result
        """
        asset = Web3.to_checksum_address(asset)
        on_behalf_of = Web3.to_checksum_address(on_behalf_of)
        
        # First approve the pool to spend tokens
        await self._approve_token(asset, self.pool_address, amount)
        
        # Build supply transaction
        tx = self.pool_contract.functions.supply(
            asset,
            amount,
            on_behalf_of,
            referral_code
        ).build_transaction({
            'from': on_behalf_of,
            'gas': 300000,
            'nonce': self.web3.eth.get_transaction_count(on_behalf_of),
        })
        
        return await self._send_transaction(tx)

    async def withdraw(
        self,
        asset: str,
        amount: int,
        to: str
    ) -> Dict:
        """
        Withdraw assets from Aave.
        
        Args:
            asset: Asset address to withdraw
            amount: Amount to withdraw (use max uint256 for all)
            to: Address to receive withdrawn assets
            
        Returns:
            Transaction result
        """
        asset = Web3.to_checksum_address(asset)
        to = Web3.to_checksum_address(to)
        
        tx = self.pool_contract.functions.withdraw(
            asset,
            amount,
            to
        ).build_transaction({
            'from': to,
            'gas': 300000,
            'nonce': self.web3.eth.get_transaction_count(to),
        })
        
        return await self._send_transaction(tx)

    async def borrow(
        self,
        asset: str,
        amount: int,
        interest_rate_mode: int,  # 1 = stable, 2 = variable
        on_behalf_of: str,
        referral_code: int = 0
    ) -> Dict:
        """
        Borrow assets from Aave.
        
        Args:
            asset: Asset address to borrow
            amount: Amount to borrow
            interest_rate_mode: 1 for stable, 2 for variable
            on_behalf_of: Address that will receive the debt
            referral_code: Optional referral code
            
        Returns:
            Transaction result
        """
        asset = Web3.to_checksum_address(asset)
        on_behalf_of = Web3.to_checksum_address(on_behalf_of)
        
        tx = self.pool_contract.functions.borrow(
            asset,
            amount,
            interest_rate_mode,
            referral_code,
            on_behalf_of
        ).build_transaction({
            'from': on_behalf_of,
            'gas': 400000,
            'nonce': self.web3.eth.get_transaction_count(on_behalf_of),
        })
        
        return await self._send_transaction(tx)

    async def repay(
        self,
        asset: str,
        amount: int,
        interest_rate_mode: int,
        on_behalf_of: str
    ) -> Dict:
        """
        Repay borrowed assets.
        
        Args:
            asset: Asset address to repay
            amount: Amount to repay (use max uint256 for all)
            interest_rate_mode: 1 for stable, 2 for variable
            on_behalf_of: Address of the debt holder
            
        Returns:
            Transaction result
        """
        asset = Web3.to_checksum_address(asset)
        on_behalf_of = Web3.to_checksum_address(on_behalf_of)
        
        # Approve repayment
        await self._approve_token(asset, self.pool_address, amount)
        
        tx = self.pool_contract.functions.repay(
            asset,
            amount,
            interest_rate_mode,
            on_behalf_of
        ).build_transaction({
            'from': on_behalf_of,
            'gas': 300000,
            'nonce': self.web3.eth.get_transaction_count(on_behalf_of),
        })
        
        return await self._send_transaction(tx)

    async def get_user_account_data(self, user: str) -> Dict:
        """
        Get user's account data including health factor.
        
        Returns:
            Dict with collateral, debt, health factor, etc.
        """
        user = Web3.to_checksum_address(user)
        
        result = self.pool_contract.functions.getUserAccountData(user).call()
        
        return {
            "total_collateral_base": result[0] / 1e8,  # In USD (8 decimals)
            "total_debt_base": result[1] / 1e8,
            "available_borrows_base": result[2] / 1e8,
            "liquidation_threshold": result[3] / 10000,  # Percentage
            "ltv": result[4] / 10000,
            "health_factor": result[5] / 1e18 if result[1] > 0 else float('inf'),
        }

    async def get_reserve_data(self, asset: str) -> AaveReserveData:
        """
        Get reserve (market) data for an asset.
        
        Returns:
            AaveReserveData with APYs and other info
        """
        asset = Web3.to_checksum_address(asset)
        
        result = self.pool_contract.functions.getReserveData(asset).call()
        
        # Convert rates from ray (27 decimals) to percentage
        RAY = 10**27
        supply_apy = (result[2] / RAY) * 100
        borrow_apy_variable = (result[4] / RAY) * 100
        borrow_apy_stable = (result[5] / RAY) * 100
        
        return AaveReserveData(
            asset=asset,
            supply_apy=supply_apy,
            borrow_apy_variable=borrow_apy_variable,
            borrow_apy_stable=borrow_apy_stable,
            liquidity_index=result[1],
            a_token_address=result[8],
            total_supply=Decimal(0),  # Would need additional call
            total_borrows=Decimal(0),
            utilization_rate=0.0,
        )

    async def get_health_factor(self, user: str) -> float:
        """Get user's current health factor."""
        data = await self.get_user_account_data(user)
        return data["health_factor"]

    async def get_supply_apy(self, asset: str) -> float:
        """Get current supply APY for an asset."""
        data = await self.get_reserve_data(asset)
        return data.supply_apy

    async def get_borrow_apy(self, asset: str, stable: bool = False) -> float:
        """Get current borrow APY for an asset."""
        data = await self.get_reserve_data(asset)
        return data.borrow_apy_stable if stable else data.borrow_apy_variable

    async def _approve_token(self, token: str, spender: str, amount: int):
        """Approve token spending."""
        token_contract = self.web3.eth.contract(
            address=Web3.to_checksum_address(token),
            abi=ERC20_ABI
        )
        
        # Check current allowance
        # If sufficient, skip approval
        
        tx = token_contract.functions.approve(
            Web3.to_checksum_address(spender),
            amount
        ).build_transaction({
            'gas': 100000,
        })
        
        return await self._send_transaction(tx)

    async def _send_transaction(self, tx: Dict) -> Dict:
        """Sign and send a transaction."""
        # In production: Sign with private key and send
        # For now, return mock success
        return {
            "status": "success",
            "tx_hash": "0x...",
            "gas_used": tx.get("gas", 0),
        }

    def get_protocol_name(self) -> str:
        return self.PROTOCOL_NAME

    def get_supported_assets(self) -> List[str]:
        return list(self.ASSETS.keys())
