// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import "@openzeppelin/contracts/access/Ownable.sol";

/**
 * @title MockERC20
 * @notice Mock ERC20 token for testing purposes
 * @dev Allows anyone to mint tokens for testing
 */
contract MockERC20 is ERC20, Ownable {
    uint8 private _decimals;
    
    /**
     * @notice Constructor
     * @param name Token name
     * @param symbol Token symbol
     * @param decimals_ Number of decimals
     */
    constructor(
        string memory name,
        string memory symbol,
        uint8 decimals_
    ) ERC20(name, symbol) Ownable(msg.sender) {
        _decimals = decimals_;
    }
    
    /**
     * @notice Returns the number of decimals
     */
    function decimals() public view virtual override returns (uint8) {
        return _decimals;
    }
    
    /**
     * @notice Mint tokens to an address
     * @param to Recipient address
     * @param amount Amount to mint
     */
    function mint(address to, uint256 amount) external {
        _mint(to, amount);
    }
    
    /**
     * @notice Burn tokens from caller
     * @param amount Amount to burn
     */
    function burn(uint256 amount) external {
        _burn(msg.sender, amount);
    }
    
    /**
     * @notice Burn tokens from an address (requires approval)
     * @param from Address to burn from
     * @param amount Amount to burn
     */
    function burnFrom(address from, uint256 amount) external {
        _spendAllowance(from, msg.sender, amount);
        _burn(from, amount);
    }
}


/**
 * @title MockWETH
 * @notice Mock Wrapped ETH for testing
 */
contract MockWETH is MockERC20 {
    event Deposit(address indexed dst, uint256 wad);
    event Withdrawal(address indexed src, uint256 wad);
    
    constructor() MockERC20("Wrapped Ether", "WETH", 18) {}
    
    /**
     * @notice Deposit ETH and receive WETH
     */
    function deposit() external payable {
        _mint(msg.sender, msg.value);
        emit Deposit(msg.sender, msg.value);
    }
    
    /**
     * @notice Withdraw WETH and receive ETH
     * @param wad Amount to withdraw
     */
    function withdraw(uint256 wad) external {
        require(balanceOf(msg.sender) >= wad, "Insufficient balance");
        _burn(msg.sender, wad);
        payable(msg.sender).transfer(wad);
        emit Withdrawal(msg.sender, wad);
    }
    
    /**
     * @notice Receive ETH and mint WETH
     */
    receive() external payable {
        _mint(msg.sender, msg.value);
        emit Deposit(msg.sender, msg.value);
    }
}


/**
 * @title MockChainlinkAggregator
 * @notice Mock Chainlink price feed for testing
 */
contract MockChainlinkAggregator {
    int256 private _price;
    uint8 private _decimals;
    string private _description;
    uint256 private _updatedAt;
    
    constructor(
        int256 initialPrice,
        uint8 decimals_,
        string memory description_
    ) {
        _price = initialPrice;
        _decimals = decimals_;
        _description = description_;
        _updatedAt = block.timestamp;
    }
    
    function decimals() external view returns (uint8) {
        return _decimals;
    }
    
    function description() external view returns (string memory) {
        return _description;
    }
    
    function version() external pure returns (uint256) {
        return 1;
    }
    
    function latestRoundData() external view returns (
        uint80 roundId,
        int256 answer,
        uint256 startedAt,
        uint256 updatedAt,
        uint80 answeredInRound
    ) {
        return (
            1,
            _price,
            _updatedAt,
            _updatedAt,
            1
        );
    }
    
    function setPrice(int256 newPrice) external {
        _price = newPrice;
        _updatedAt = block.timestamp;
    }
}


/**
 * @title MockAavePool
 * @notice Mock Aave V3 Pool for testing
 */
contract MockAavePool {
    mapping(address => mapping(address => uint256)) public supplies;
    mapping(address => mapping(address => uint256)) public borrows;
    
    uint256 public constant HEALTH_FACTOR_DECIMALS = 1e18;
    
    function supply(
        address asset,
        uint256 amount,
        address onBehalfOf,
        uint16 /* referralCode */
    ) external {
        IERC20(asset).transferFrom(msg.sender, address(this), amount);
        supplies[onBehalfOf][asset] += amount;
    }
    
    function withdraw(
        address asset,
        uint256 amount,
        address to
    ) external returns (uint256) {
        require(supplies[msg.sender][asset] >= amount, "Insufficient supply");
        supplies[msg.sender][asset] -= amount;
        IERC20(asset).transfer(to, amount);
        return amount;
    }
    
    function borrow(
        address asset,
        uint256 amount,
        uint256 /* interestRateMode */,
        uint16 /* referralCode */,
        address onBehalfOf
    ) external {
        borrows[onBehalfOf][asset] += amount;
        IERC20(asset).transfer(msg.sender, amount);
    }
    
    function repay(
        address asset,
        uint256 amount,
        uint256 /* interestRateMode */,
        address onBehalfOf
    ) external returns (uint256) {
        uint256 debt = borrows[onBehalfOf][asset];
        uint256 paybackAmount = amount > debt ? debt : amount;
        
        IERC20(asset).transferFrom(msg.sender, address(this), paybackAmount);
        borrows[onBehalfOf][asset] -= paybackAmount;
        
        return paybackAmount;
    }
    
    function getUserAccountData(address user) external view returns (
        uint256 totalCollateralBase,
        uint256 totalDebtBase,
        uint256 availableBorrowsBase,
        uint256 currentLiquidationThreshold,
        uint256 ltv,
        uint256 healthFactor
    ) {
        // Simplified mock - in production would aggregate across all assets
        totalCollateralBase = 100000 * 1e8; // $100k in 8 decimals
        totalDebtBase = 50000 * 1e8; // $50k
        availableBorrowsBase = 30000 * 1e8;
        currentLiquidationThreshold = 8000; // 80%
        ltv = 7500; // 75%
        healthFactor = 2 * HEALTH_FACTOR_DECIMALS; // 2.0
    }
}

interface IERC20 {
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
    function transfer(address to, uint256 amount) external returns (bool);
}
