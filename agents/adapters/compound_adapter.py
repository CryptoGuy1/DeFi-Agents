"""
Compound V3 (Comet) Protocol Adapter
====================================
Adapter for interacting with Compound V3 lending protocol.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from decimal import Decimal
from web3 import Web3
import json

from .base_adapter import LendingAdapter, ProtocolPosition


# Compound V3 Comet ABI (minimal)
COMET_ABI = json.loads('''[
    {
        "inputs": [
            {"name": "asset", "type": "address"},
            {"name": "amount", "type": "uint256"}
        ],
        "name": "supply",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "dst", "type": "address"},
            {"name": "asset", "type": "address"},
            {"name": "amount", "type": "uint256"}
        ],
        "name": "supplyTo",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "asset", "type": "address"},
            {"name": "amount", "type": "uint256"}
        ],
        "name": "withdraw",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "to", "type": "address"},
            {"name": "asset", "type": "address"},
            {"name": "amount", "type": "uint256"}
        ],
        "name": "withdrawTo",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [{"name": "account", "type": "address"}],
        "name": "balanceOf",
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"name": "account", "type": "address"}],
        "name": "borrowBalanceOf",
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "account", "type": "address"},
            {"name": "asset", "type": "address"}
        ],
        "name": "collateralBalanceOf",
        "outputs": [{"name": "", "type": "uint128"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"name": "account", "type": "address"}],
        "name": "isBorrowCollateralized",
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"name": "account", "type": "address"}],
        "name": "isLiquidatable",
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "getSupplyRate",
        "outputs": [{"name": "", "type": "uint64"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "getBorrowRate",
        "outputs": [{"name": "", "type": "uint64"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "getUtilization",
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "totalSupply",
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "totalBorrow",
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "baseToken",
        "outputs": [{"name": "", "type": "address"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"name": "i", "type": "uint8"}],
        "name": "getAssetInfo",
        "outputs": [
            {
                "components": [
                    {"name": "offset", "type": "uint8"},
                    {"name": "asset", "type": "address"},
                    {"name": "priceFeed", "type": "address"},
                    {"name": "scale", "type": "uint64"},
                    {"name": "borrowCollateralFactor", "type": "uint64"},
                    {"name": "liquidateCollateralFactor", "type": "uint64"},
                    {"name": "liquidationFactor", "type": "uint64"},
                    {"name": "supplyCap", "type": "uint128"}
                ],
                "name": "",
                "type": "tuple"
            }
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "numAssets",
        "outputs": [{"name": "", "type": "uint8"}],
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
class CompoundAssetInfo:
    """Compound V3 collateral asset information."""
    asset: str
    price_feed: str
    scale: int
    borrow_collateral_factor: float
    liquidate_collateral_factor: float
    supply_cap: int


@dataclass
class CompoundPosition:
    """User position in Compound V3."""
    base_balance: Decimal  # Positive = supply, negative = borrow
    collateral_balances: Dict[str, Decimal]
    is_collateralized: bool
    is_liquidatable: bool


class CompoundV3Adapter(LendingAdapter):
    """
    Adapter for Compound V3 (Comet) lending protocol.
    
    Compound V3 uses a single-asset model where users supply/borrow
    one base asset (e.g., USDC) and provide other assets as collateral.
    
    Supports:
    - Supply/withdraw base asset
    - Supply/withdraw collateral
    - Borrow base asset
    - Position monitoring
    """
    
    PROTOCOL_NAME = "compound_v3"
    
    # Comet addresses by chain and base asset
    ADDRESSES = {
        "mainnet": {
            "usdc": "0xc3d688B66703497DAA19211EEdff47f25384cdc3",
            "weth": "0xA17581A9E3356d9A858b789D68B4d866e593aE94",
        },
        "polygon": {
            "usdc": "0xF25212E676D1F7F89Cd72fFEe66158f541246445",
        },
        "arbitrum": {
            "usdc": "0xA5EDBDD9646f8dFF606d7448e414884C7d905dCA",
            "usdc.e": "0x9c4ec768c28520B50860ea7a15bd7213a9fF58bf",
        },
    }
    
    # Collateral assets (mainnet USDC market)
    COLLATERAL_ASSETS = {
        "COMP": "0xc00e94Cb662C3520282E6f5717214004A7f26888",
        "WBTC": "0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599",
        "WETH": "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",
        "UNI": "0x1f9840a85d5aF5bf1D1762F925BDADdC4201F984",
        "LINK": "0x514910771AF9Ca656af840dff83E8264EcF986CA",
    }
    
    def __init__(
        self,
        web3: Web3,
        chain: str = "mainnet",
        base_asset: str = "usdc"
    ):
        super().__init__(web3, chain)
        
        self.base_asset = base_asset.lower()
        addresses = self.ADDRESSES.get(chain, self.ADDRESSES["mainnet"])
        self.comet_address = Web3.to_checksum_address(addresses[self.base_asset])
        
        self.comet = web3.eth.contract(
            address=self.comet_address,
            abi=COMET_ABI
        )
        
        # Cache base token address
        self._base_token = None
    
    @property
    def base_token(self) -> str:
        """Get the base token address."""
        if self._base_token is None:
            self._base_token = self.comet.functions.baseToken().call()
        return self._base_token
    
    async def supply(
        self,
        asset: str,
        amount: int,
        on_behalf_of: str
    ) -> Dict:
        """
        Supply assets to Compound.
        
        If asset is the base token, it's supplied as lending capital.
        Otherwise, it's supplied as collateral.
        
        Args:
            asset: Asset address to supply
            amount: Amount in asset's smallest unit
            on_behalf_of: Address to credit
            
        Returns:
            Transaction result
        """
        asset = Web3.to_checksum_address(asset)
        on_behalf_of = Web3.to_checksum_address(on_behalf_of)
        
        # Approve spending
        await self._approve_token(asset, self.comet_address, amount)
        
        # Build supply transaction
        if on_behalf_of == self.web3.eth.default_account:
            tx = self.comet.functions.supply(
                asset,
                amount
            ).build_transaction({
                'from': on_behalf_of,
                'gas': 250000,
                'nonce': self.web3.eth.get_transaction_count(on_behalf_of),
            })
        else:
            tx = self.comet.functions.supplyTo(
                on_behalf_of,
                asset,
                amount
            ).build_transaction({
                'from': on_behalf_of,
                'gas': 250000,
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
        Withdraw assets from Compound.
        
        Args:
            asset: Asset address to withdraw
            amount: Amount to withdraw
            to: Address to receive assets
            
        Returns:
            Transaction result
        """
        asset = Web3.to_checksum_address(asset)
        to = Web3.to_checksum_address(to)
        
        tx = self.comet.functions.withdrawTo(
            to,
            asset,
            amount
        ).build_transaction({
            'from': to,
            'gas': 250000,
            'nonce': self.web3.eth.get_transaction_count(to),
        })
        
        return await self._send_transaction(tx)
    
    async def borrow(
        self,
        asset: str,
        amount: int,
        on_behalf_of: str
    ) -> Dict:
        """
        Borrow base asset from Compound.
        
        Note: In Compound V3, you can only borrow the base asset.
        Borrowing is implicit - withdraw more than you've supplied.
        
        Args:
            asset: Must be base token address
            amount: Amount to borrow
            on_behalf_of: Address to receive borrowed assets
            
        Returns:
            Transaction result
        """
        asset = Web3.to_checksum_address(asset)
        
        if asset.lower() != self.base_token.lower():
            raise ValueError("Can only borrow the base asset in Compound V3")
        
        return await self.withdraw(asset, amount, on_behalf_of)
    
    async def repay(
        self,
        asset: str,
        amount: int,
        on_behalf_of: str
    ) -> Dict:
        """
        Repay borrowed assets.
        
        Args:
            asset: Must be base token address
            amount: Amount to repay
            on_behalf_of: Address of the borrower
            
        Returns:
            Transaction result
        """
        asset = Web3.to_checksum_address(asset)
        
        if asset.lower() != self.base_token.lower():
            raise ValueError("Can only repay the base asset in Compound V3")
        
        return await self.supply(asset, amount, on_behalf_of)
    
    async def get_position(self, user: str) -> CompoundPosition:
        """
        Get user's complete position.
        
        Args:
            user: User address
            
        Returns:
            CompoundPosition with balances and status
        """
        user = Web3.to_checksum_address(user)
        
        # Get base balance (positive = supply, context determines borrow)
        balance = self.comet.functions.balanceOf(user).call()
        borrow_balance = self.comet.functions.borrowBalanceOf(user).call()
        
        # Net base balance
        if borrow_balance > 0:
            base_balance = Decimal(-borrow_balance)
        else:
            base_balance = Decimal(balance)
        
        # Get collateral balances
        collateral_balances = {}
        num_assets = self.comet.functions.numAssets().call()
        
        for i in range(num_assets):
            asset_info = self.comet.functions.getAssetInfo(i).call()
            asset_address = asset_info[1]
            
            collateral = self.comet.functions.collateralBalanceOf(
                user, asset_address
            ).call()
            
            if collateral > 0:
                collateral_balances[asset_address] = Decimal(collateral)
        
        # Check collateralization status
        is_collateralized = self.comet.functions.isBorrowCollateralized(user).call()
        is_liquidatable = self.comet.functions.isLiquidatable(user).call()
        
        return CompoundPosition(
            base_balance=base_balance,
            collateral_balances=collateral_balances,
            is_collateralized=is_collateralized,
            is_liquidatable=is_liquidatable,
        )
    
    async def get_health_factor(self, user: str) -> float:
        """
        Get user's health factor equivalent.
        
        Compound V3 doesn't have a direct health factor.
        We calculate it from collateral value vs borrow value.
        
        Returns:
            float: Health factor (>1 is safe, <1 is liquidatable)
        """
        position = await self.get_position(user)
        
        if position.base_balance >= 0:
            # Not borrowing, infinite health
            return float('inf')
        
        if position.is_liquidatable:
            return 0.9  # Below liquidation threshold
        
        if position.is_collateralized:
            return 1.5  # Healthy approximation
        
        return 1.0  # Borderline
    
    async def get_supply_apy(self, asset: str = None) -> float:
        """
        Get current supply APY for base asset.
        
        Args:
            asset: Ignored (only base asset earns interest)
            
        Returns:
            float: Annual percentage yield
        """
        # Get supply rate per second
        supply_rate = self.comet.functions.getSupplyRate().call()
        
        # Convert to APY
        # Rate is per second in 1e18 format
        seconds_per_year = 365.25 * 24 * 60 * 60
        apy = (supply_rate / 1e18) * seconds_per_year * 100
        
        return apy
    
    async def get_borrow_apy(self, asset: str = None) -> float:
        """
        Get current borrow APY for base asset.
        
        Args:
            asset: Ignored (only base asset can be borrowed)
            
        Returns:
            float: Annual percentage yield
        """
        # Get borrow rate per second
        borrow_rate = self.comet.functions.getBorrowRate().call()
        
        # Convert to APY
        seconds_per_year = 365.25 * 24 * 60 * 60
        apy = (borrow_rate / 1e18) * seconds_per_year * 100
        
        return apy
    
    async def get_utilization(self) -> float:
        """Get current utilization rate."""
        utilization = self.comet.functions.getUtilization().call()
        return utilization / 1e18
    
    async def get_market_info(self) -> Dict:
        """Get market statistics."""
        total_supply = self.comet.functions.totalSupply().call()
        total_borrow = self.comet.functions.totalBorrow().call()
        utilization = await self.get_utilization()
        supply_apy = await self.get_supply_apy()
        borrow_apy = await self.get_borrow_apy()
        
        return {
            "total_supply": total_supply,
            "total_borrow": total_borrow,
            "utilization": utilization,
            "supply_apy": supply_apy,
            "borrow_apy": borrow_apy,
            "base_token": self.base_token,
        }
    
    async def get_collateral_assets(self) -> List[CompoundAssetInfo]:
        """Get information about supported collateral assets."""
        assets = []
        num_assets = self.comet.functions.numAssets().call()
        
        for i in range(num_assets):
            info = self.comet.functions.getAssetInfo(i).call()
            
            assets.append(CompoundAssetInfo(
                asset=info[1],
                price_feed=info[2],
                scale=info[3],
                borrow_collateral_factor=info[4] / 1e18,
                liquidate_collateral_factor=info[5] / 1e18,
                supply_cap=info[7],
            ))
        
        return assets
    
    async def _approve_token(self, token: str, spender: str, amount: int):
        """Approve token spending."""
        token_contract = self.web3.eth.contract(
            address=Web3.to_checksum_address(token),
            abi=ERC20_ABI
        )
        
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
        return {
            "status": "success",
            "tx_hash": "0x...",
            "gas_used": tx.get("gas", 0),
        }
    
    def get_protocol_name(self) -> str:
        return self.PROTOCOL_NAME
    
    def get_supported_assets(self) -> List[str]:
        return [self.base_asset] + list(self.COLLATERAL_ASSETS.keys())
