// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title IProtocolAdapter
 * @notice Base interface for all DeFi protocol adapters
 */
interface IProtocolAdapter {
    /// @notice Get the name of the protocol
    function protocolName() external view returns (string memory);
    
    /// @notice Get supported actions
    function supportedActions() external view returns (string[] memory);
    
    /// @notice Check if protocol is healthy
    function isHealthy() external view returns (bool);
    
    /// @notice Get current TVL in the protocol
    function getTVL() external view returns (uint256);
}

/**
 * @title ILendingAdapter
 * @notice Interface for lending protocol adapters (Aave, Compound)
 */
interface ILendingAdapter is IProtocolAdapter {
    struct LendingPosition {
        address asset;
        uint256 supplied;
        uint256 borrowed;
        uint256 supplyAPY;      // Basis points
        uint256 borrowAPY;      // Basis points
        uint256 healthFactor;   // Scaled by 1e18
        uint256 liquidationThreshold;  // Basis points
    }
    
    /// @notice Supply assets to the lending protocol
    function supply(address asset, uint256 amount) external returns (bool);
    
    /// @notice Withdraw assets from the lending protocol
    function withdraw(address asset, uint256 amount) external returns (bool);
    
    /// @notice Borrow assets from the lending protocol
    function borrow(address asset, uint256 amount) external returns (bool);
    
    /// @notice Repay borrowed assets
    function repay(address asset, uint256 amount) external returns (bool);
    
    /// @notice Get current position for an account
    function getPosition(address account) external view returns (LendingPosition memory);
    
    /// @notice Get supply APY for an asset
    function getSupplyAPY(address asset) external view returns (uint256);
    
    /// @notice Get borrow APY for an asset
    function getBorrowAPY(address asset) external view returns (uint256);
    
    /// @notice Get health factor for an account
    function getHealthFactor(address account) external view returns (uint256);
    
    /// @notice Get liquidation threshold for an asset
    function getLiquidationThreshold(address asset) external view returns (uint256);
}

/**
 * @title IDEXAdapter
 * @notice Interface for DEX adapters (Uniswap, Curve, Balancer)
 */
interface IDEXAdapter is IProtocolAdapter {
    struct SwapParams {
        address tokenIn;
        address tokenOut;
        uint256 amountIn;
        uint256 minAmountOut;
        uint256 deadline;
        bytes path;  // Encoded path for multi-hop swaps
    }
    
    struct LiquidityParams {
        address tokenA;
        address tokenB;
        uint256 amountA;
        uint256 amountB;
        uint256 minAmountA;
        uint256 minAmountB;
        uint256 deadline;
    }
    
    /// @notice Execute a token swap
    function swap(SwapParams calldata params) external returns (uint256 amountOut);
    
    /// @notice Get expected output for a swap
    function getAmountOut(
        address tokenIn,
        address tokenOut,
        uint256 amountIn
    ) external view returns (uint256);
    
    /// @notice Add liquidity to a pool
    function addLiquidity(LiquidityParams calldata params) external returns (uint256 liquidity);
    
    /// @notice Remove liquidity from a pool
    function removeLiquidity(
        address tokenA,
        address tokenB,
        uint256 liquidity,
        uint256 minAmountA,
        uint256 minAmountB,
        uint256 deadline
    ) external returns (uint256 amountA, uint256 amountB);
    
    /// @notice Get pool reserves
    function getReserves(address tokenA, address tokenB) external view returns (uint256, uint256);
    
    /// @notice Get pool price
    function getPrice(address tokenA, address tokenB) external view returns (uint256);
}

/**
 * @title IYieldAdapter
 * @notice Interface for yield farming adapters
 */
interface IYieldAdapter is IProtocolAdapter {
    struct YieldPosition {
        address pool;
        uint256 staked;
        uint256 pendingRewards;
        uint256 apy;  // Basis points
        address[] rewardTokens;
    }
    
    /// @notice Stake tokens in a yield farm
    function stake(address pool, uint256 amount) external returns (bool);
    
    /// @notice Unstake tokens from a yield farm
    function unstake(address pool, uint256 amount) external returns (bool);
    
    /// @notice Claim rewards from a yield farm
    function claimRewards(address pool) external returns (uint256[] memory);
    
    /// @notice Get position in a yield farm
    function getYieldPosition(address account, address pool) external view returns (YieldPosition memory);
    
    /// @notice Get current APY for a pool
    function getAPY(address pool) external view returns (uint256);
    
    /// @notice Get all available pools
    function getAvailablePools() external view returns (address[] memory);
}

/**
 * @title IFlashLoanAdapter
 * @notice Interface for flash loan adapters (Aave, Balancer)
 */
interface IFlashLoanAdapter is IProtocolAdapter {
    struct FlashLoanParams {
        address[] assets;
        uint256[] amounts;
        bytes params;  // Encoded callback data
    }
    
    /// @notice Execute a flash loan
    function executeFlashLoan(FlashLoanParams calldata params) external returns (bool);
    
    /// @notice Get flash loan fee for an asset
    function getFlashLoanFee(address asset) external view returns (uint256);
    
    /// @notice Check if flash loan is available for an asset
    function isFlashLoanAvailable(address asset, uint256 amount) external view returns (bool);
}

/**
 * @title IPriceOracle
 * @notice Interface for price oracle adapters
 */
interface IPriceOracle {
    /// @notice Get price of an asset in USD (8 decimals)
    function getPrice(address asset) external view returns (uint256);
    
    /// @notice Get price with timestamp
    function getPriceWithTimestamp(address asset) external view returns (uint256 price, uint256 timestamp);
    
    /// @notice Check if price is stale
    function isPriceStale(address asset) external view returns (bool);
}
