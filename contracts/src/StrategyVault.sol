// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import "@openzeppelin/contracts/token/ERC20/extensions/ERC4626.sol";
import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/security/ReentrancyGuard.sol";
import "@openzeppelin/contracts/security/Pausable.sol";

/**
 * @title StrategyVault
 * @notice ERC-4626 vault for multi-agent DeFi strategy execution
 * @dev Holds user deposits and allows registered agents to execute strategies
 */
contract StrategyVault is ERC4626, AccessControl, ReentrancyGuard, Pausable {
    using SafeERC20 for IERC20;

    // ============================================
    // Roles
    // ============================================
    bytes32 public constant AGENT_ROLE = keccak256("AGENT_ROLE");
    bytes32 public constant RISK_MANAGER_ROLE = keccak256("RISK_MANAGER_ROLE");
    bytes32 public constant EMERGENCY_ROLE = keccak256("EMERGENCY_ROLE");

    // ============================================
    // State Variables
    // ============================================
    
    // Strategy execution tracking
    struct StrategyExecution {
        uint256 id;
        address agent;
        string strategyType;  // "yield", "arbitrage", "rebalance", etc.
        address targetProtocol;
        uint256 amount;
        uint256 timestamp;
        bool success;
        string reasoning;  // AI agent's reasoning for the action
        bytes32 decisionHash;  // Hash of full decision data (stored off-chain)
    }
    
    mapping(uint256 => StrategyExecution) public executions;
    uint256 public executionCount;
    
    // Position tracking
    struct Position {
        address protocol;
        address asset;
        uint256 amount;
        uint256 entryTimestamp;
        uint256 entryPrice;  // In USD with 8 decimals
        string positionType;  // "lending", "liquidity", "staking"
    }
    
    mapping(bytes32 => Position) public positions;  // positionId => Position
    bytes32[] public activePositionIds;
    
    // Risk parameters
    uint256 public maxSingleTradePercent = 1000;  // 10% in basis points
    uint256 public maxProtocolExposurePercent = 2500;  // 25%
    uint256 public maxDrawdownPercent = 1500;  // 15%
    uint256 public highWaterMark;
    
    // Fee structure
    uint256 public managementFeeBps = 200;  // 2% annual
    uint256 public performanceFeeBps = 2000;  // 20% of profits
    uint256 public lastFeeCollection;
    address public feeRecipient;
    
    // Approval thresholds
    uint256 public approvalThreshold;  // USD value requiring human approval
    mapping(uint256 => PendingAction) public pendingActions;
    uint256 public pendingActionCount;
    
    struct PendingAction {
        uint256 id;
        address agent;
        bytes callData;
        address target;
        uint256 value;
        uint256 timestamp;
        bool executed;
        bool cancelled;
        string reasoning;
    }
    
    // ============================================
    // Events
    // ============================================
    
    event StrategyExecuted(
        uint256 indexed executionId,
        address indexed agent,
        string strategyType,
        address targetProtocol,
        uint256 amount,
        bool success,
        string reasoning
    );
    
    event PositionOpened(
        bytes32 indexed positionId,
        address protocol,
        address asset,
        uint256 amount,
        string positionType
    );
    
    event PositionClosed(
        bytes32 indexed positionId,
        uint256 pnl,
        bool profitable
    );
    
    event ActionQueued(
        uint256 indexed actionId,
        address indexed agent,
        address target,
        uint256 value,
        string reasoning
    );
    
    event ActionApproved(uint256 indexed actionId, address approver);
    event ActionCancelled(uint256 indexed actionId, address canceller);
    event RiskParametersUpdated(uint256 maxTrade, uint256 maxExposure, uint256 maxDrawdown);
    event EmergencyWithdrawal(address indexed user, uint256 amount);

    // ============================================
    // Constructor
    // ============================================
    
    constructor(
        IERC20 _asset,
        string memory _name,
        string memory _symbol,
        address _feeRecipient,
        uint256 _approvalThreshold
    ) ERC4626(_asset) ERC20(_name, _symbol) {
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(EMERGENCY_ROLE, msg.sender);
        _grantRole(RISK_MANAGER_ROLE, msg.sender);
        
        feeRecipient = _feeRecipient;
        approvalThreshold = _approvalThreshold;
        lastFeeCollection = block.timestamp;
        highWaterMark = 0;
    }

    // ============================================
    // Agent Execution Functions
    // ============================================
    
    /**
     * @notice Execute a strategy action (for registered agents)
     * @param target Target contract to call
     * @param callData Encoded function call
     * @param strategyType Type of strategy being executed
     * @param reasoning AI agent's reasoning for this action
     */
    function executeStrategy(
        address target,
        bytes calldata callData,
        string calldata strategyType,
        string calldata reasoning
    ) external onlyRole(AGENT_ROLE) nonReentrant whenNotPaused returns (bool success, bytes memory result) {
        // Check risk parameters
        require(_checkRiskLimits(), "Risk limits exceeded");
        
        // Execute the call
        (success, result) = target.call(callData);
        
        // Record execution
        executionCount++;
        executions[executionCount] = StrategyExecution({
            id: executionCount,
            agent: msg.sender,
            strategyType: strategyType,
            targetProtocol: target,
            amount: 0,  // Updated by specific strategy handlers
            timestamp: block.timestamp,
            success: success,
            reasoning: reasoning,
            decisionHash: keccak256(abi.encodePacked(reasoning, block.timestamp, msg.sender))
        });
        
        emit StrategyExecuted(
            executionCount,
            msg.sender,
            strategyType,
            target,
            0,
            success,
            reasoning
        );
        
        return (success, result);
    }
    
    /**
     * @notice Execute a strategy with token approval
     * @param token Token to approve
     * @param spender Address to approve
     * @param amount Amount to approve
     * @param target Target contract to call
     * @param callData Encoded function call
     * @param strategyType Type of strategy
     * @param reasoning AI reasoning
     */
    function executeStrategyWithApproval(
        address token,
        address spender,
        uint256 amount,
        address target,
        bytes calldata callData,
        string calldata strategyType,
        string calldata reasoning
    ) external onlyRole(AGENT_ROLE) nonReentrant whenNotPaused returns (bool success, bytes memory result) {
        require(_checkRiskLimits(), "Risk limits exceeded");
        require(_checkTradeSize(amount), "Trade size exceeds limit");
        
        // Approve token spending
        IERC20(token).safeApprove(spender, 0);
        IERC20(token).safeApprove(spender, amount);
        
        // Execute
        (success, result) = target.call(callData);
        
        // Reset approval
        IERC20(token).safeApprove(spender, 0);
        
        // Record execution
        executionCount++;
        executions[executionCount] = StrategyExecution({
            id: executionCount,
            agent: msg.sender,
            strategyType: strategyType,
            targetProtocol: target,
            amount: amount,
            timestamp: block.timestamp,
            success: success,
            reasoning: reasoning,
            decisionHash: keccak256(abi.encodePacked(reasoning, block.timestamp, msg.sender))
        });
        
        emit StrategyExecuted(
            executionCount,
            msg.sender,
            strategyType,
            target,
            amount,
            success,
            reasoning
        );
        
        return (success, result);
    }

    // ============================================
    // Position Management
    // ============================================
    
    /**
     * @notice Open a new position (called by agents)
     */
    function openPosition(
        address protocol,
        address asset,
        uint256 amount,
        uint256 entryPrice,
        string calldata positionType
    ) external onlyRole(AGENT_ROLE) returns (bytes32 positionId) {
        positionId = keccak256(abi.encodePacked(protocol, asset, block.timestamp, msg.sender));
        
        positions[positionId] = Position({
            protocol: protocol,
            asset: asset,
            amount: amount,
            entryTimestamp: block.timestamp,
            entryPrice: entryPrice,
            positionType: positionType
        });
        
        activePositionIds.push(positionId);
        
        emit PositionOpened(positionId, protocol, asset, amount, positionType);
        
        return positionId;
    }
    
    /**
     * @notice Close a position
     */
    function closePosition(
        bytes32 positionId,
        uint256 exitPrice
    ) external onlyRole(AGENT_ROLE) {
        Position storage pos = positions[positionId];
        require(pos.amount > 0, "Position not found");
        
        // Calculate PnL
        int256 pnl = int256(exitPrice) - int256(pos.entryPrice);
        pnl = (pnl * int256(pos.amount)) / 1e18;
        
        emit PositionClosed(positionId, uint256(pnl > 0 ? pnl : -pnl), pnl > 0);
        
        // Remove from active positions
        _removeActivePosition(positionId);
        delete positions[positionId];
    }
    
    function _removeActivePosition(bytes32 positionId) internal {
        for (uint256 i = 0; i < activePositionIds.length; i++) {
            if (activePositionIds[i] == positionId) {
                activePositionIds[i] = activePositionIds[activePositionIds.length - 1];
                activePositionIds.pop();
                break;
            }
        }
    }

    // ============================================
    // Human-in-the-Loop Approval
    // ============================================
    
    /**
     * @notice Queue an action for human approval (high-value actions)
     */
    function queueAction(
        address target,
        bytes calldata callData,
        uint256 value,
        string calldata reasoning
    ) external onlyRole(AGENT_ROLE) returns (uint256 actionId) {
        pendingActionCount++;
        actionId = pendingActionCount;
        
        pendingActions[actionId] = PendingAction({
            id: actionId,
            agent: msg.sender,
            callData: callData,
            target: target,
            value: value,
            timestamp: block.timestamp,
            executed: false,
            cancelled: false,
            reasoning: reasoning
        });
        
        emit ActionQueued(actionId, msg.sender, target, value, reasoning);
        
        return actionId;
    }
    
    /**
     * @notice Approve and execute a queued action
     */
    function approveAction(uint256 actionId) external onlyRole(DEFAULT_ADMIN_ROLE) nonReentrant {
        PendingAction storage action = pendingActions[actionId];
        require(!action.executed, "Already executed");
        require(!action.cancelled, "Action cancelled");
        
        action.executed = true;
        
        (bool success, ) = action.target.call(action.callData);
        require(success, "Execution failed");
        
        emit ActionApproved(actionId, msg.sender);
    }
    
    /**
     * @notice Cancel a queued action
     */
    function cancelAction(uint256 actionId) external {
        PendingAction storage action = pendingActions[actionId];
        require(
            hasRole(DEFAULT_ADMIN_ROLE, msg.sender) || 
            hasRole(RISK_MANAGER_ROLE, msg.sender),
            "Not authorized"
        );
        require(!action.executed, "Already executed");
        
        action.cancelled = true;
        emit ActionCancelled(actionId, msg.sender);
    }

    // ============================================
    // Risk Management
    // ============================================
    
    function _checkRiskLimits() internal view returns (bool) {
        // Check drawdown
        uint256 currentValue = totalAssets();
        if (highWaterMark > 0 && currentValue < highWaterMark) {
            uint256 drawdown = ((highWaterMark - currentValue) * 10000) / highWaterMark;
            if (drawdown > maxDrawdownPercent) {
                return false;
            }
        }
        return true;
    }
    
    function _checkTradeSize(uint256 amount) internal view returns (bool) {
        uint256 totalValue = totalAssets();
        if (totalValue == 0) return true;
        
        uint256 tradePercent = (amount * 10000) / totalValue;
        return tradePercent <= maxSingleTradePercent;
    }
    
    /**
     * @notice Update risk parameters
     */
    function setRiskParameters(
        uint256 _maxSingleTradePercent,
        uint256 _maxProtocolExposurePercent,
        uint256 _maxDrawdownPercent
    ) external onlyRole(RISK_MANAGER_ROLE) {
        require(_maxSingleTradePercent <= 5000, "Max trade too high");  // Max 50%
        require(_maxProtocolExposurePercent <= 5000, "Max exposure too high");
        require(_maxDrawdownPercent <= 5000, "Max drawdown too high");
        
        maxSingleTradePercent = _maxSingleTradePercent;
        maxProtocolExposurePercent = _maxProtocolExposurePercent;
        maxDrawdownPercent = _maxDrawdownPercent;
        
        emit RiskParametersUpdated(_maxSingleTradePercent, _maxProtocolExposurePercent, _maxDrawdownPercent);
    }
    
    /**
     * @notice Update high water mark (for performance fee calculation)
     */
    function updateHighWaterMark() external onlyRole(RISK_MANAGER_ROLE) {
        uint256 currentValue = totalAssets();
        if (currentValue > highWaterMark) {
            highWaterMark = currentValue;
        }
    }

    // ============================================
    // Fee Management
    // ============================================
    
    /**
     * @notice Collect management and performance fees
     */
    function collectFees() external nonReentrant {
        uint256 totalValue = totalAssets();
        
        // Management fee (pro-rated)
        uint256 timePassed = block.timestamp - lastFeeCollection;
        uint256 managementFee = (totalValue * managementFeeBps * timePassed) / (10000 * 365 days);
        
        // Performance fee (on profits above high water mark)
        uint256 performanceFee = 0;
        if (totalValue > highWaterMark) {
            uint256 profit = totalValue - highWaterMark;
            performanceFee = (profit * performanceFeeBps) / 10000;
        }
        
        uint256 totalFees = managementFee + performanceFee;
        
        if (totalFees > 0) {
            IERC20(asset()).safeTransfer(feeRecipient, totalFees);
        }
        
        lastFeeCollection = block.timestamp;
        
        // Update high water mark
        if (totalValue > highWaterMark) {
            highWaterMark = totalValue;
        }
    }

    // ============================================
    // Emergency Functions
    // ============================================
    
    /**
     * @notice Pause all strategy execution
     */
    function pause() external onlyRole(EMERGENCY_ROLE) {
        _pause();
    }
    
    /**
     * @notice Unpause strategy execution
     */
    function unpause() external onlyRole(EMERGENCY_ROLE) {
        _unpause();
    }
    
    /**
     * @notice Emergency withdrawal for users (when paused)
     */
    function emergencyWithdraw() external nonReentrant {
        require(paused(), "Not in emergency mode");
        
        uint256 shares = balanceOf(msg.sender);
        require(shares > 0, "No shares to withdraw");
        
        uint256 assets = previewRedeem(shares);
        _burn(msg.sender, shares);
        
        IERC20(asset()).safeTransfer(msg.sender, assets);
        
        emit EmergencyWithdrawal(msg.sender, assets);
    }

    // ============================================
    // View Functions
    // ============================================
    
    function getActivePositions() external view returns (bytes32[] memory) {
        return activePositionIds;
    }
    
    function getPosition(bytes32 positionId) external view returns (Position memory) {
        return positions[positionId];
    }
    
    function getExecution(uint256 executionId) external view returns (StrategyExecution memory) {
        return executions[executionId];
    }
    
    function getPendingAction(uint256 actionId) external view returns (PendingAction memory) {
        return pendingActions[actionId];
    }
    
    function getCurrentDrawdown() external view returns (uint256) {
        uint256 currentValue = totalAssets();
        if (highWaterMark == 0 || currentValue >= highWaterMark) {
            return 0;
        }
        return ((highWaterMark - currentValue) * 10000) / highWaterMark;
    }
}
