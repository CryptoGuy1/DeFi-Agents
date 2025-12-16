// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/security/Pausable.sol";

/**
 * @title AgentRegistry
 * @notice Registry for AI agents that can execute strategies
 * @dev Tracks agent metadata, performance, and permissions
 */
contract AgentRegistry is AccessControl, Pausable {
    
    // ============================================
    // Roles
    // ============================================
    bytes32 public constant REGISTRAR_ROLE = keccak256("REGISTRAR_ROLE");
    bytes32 public constant RISK_MANAGER_ROLE = keccak256("RISK_MANAGER_ROLE");

    // ============================================
    // Structs
    // ============================================
    
    enum AgentType {
        YIELD_OPTIMIZER,      // Finds best yield opportunities
        ARBITRAGE_HUNTER,     // Executes arbitrage trades
        LIQUIDATION_PROTECTOR,// Protects positions from liquidation
        REBALANCER,           // Rebalances portfolio
        GAS_OPTIMIZER,        // Optimizes transaction timing
        RISK_MANAGER          // Oversees other agents
    }
    
    enum AgentStatus {
        PENDING,      // Awaiting approval
        ACTIVE,       // Can execute strategies
        SUSPENDED,    // Temporarily disabled
        RETIRED       // Permanently disabled
    }
    
    struct Agent {
        uint256 id;
        address agentAddress;
        address owner;
        AgentType agentType;
        AgentStatus status;
        string name;
        string description;
        string modelVersion;      // AI model version (e.g., "gpt-4", "llama-70b")
        
        // Performance metrics
        uint256 totalExecutions;
        uint256 successfulExecutions;
        uint256 totalValueManaged;  // USD with 8 decimals
        int256 totalPnL;            // USD with 8 decimals (can be negative)
        
        // Risk metrics
        uint256 maxDrawdown;        // Basis points
        uint256 sharpeRatio;        // Scaled by 1000 (e.g., 1500 = 1.5)
        uint256 riskScore;          // 0-100
        
        // Limits
        uint256 maxPositionSize;    // Max single position in USD
        uint256 maxDailyVolume;     // Max daily volume in USD
        uint256 dailyVolumeUsed;
        uint256 lastVolumeReset;
        
        // Timestamps
        uint256 registeredAt;
        uint256 lastActiveAt;
    }
    
    struct AgentExecution {
        uint256 agentId;
        uint256 timestamp;
        string strategyType;
        uint256 amount;
        bool success;
        int256 pnl;
        bytes32 reasoningHash;  // IPFS hash of full reasoning
    }

    // ============================================
    // State Variables
    // ============================================
    
    mapping(uint256 => Agent) public agents;
    mapping(address => uint256) public agentIdByAddress;
    mapping(uint256 => AgentExecution[]) public agentExecutionHistory;
    
    uint256 public agentCount;
    uint256[] public activeAgentIds;
    
    // Protocol whitelist (protocols agents can interact with)
    mapping(address => bool) public whitelistedProtocols;
    address[] public protocolList;
    
    // Agent type limits
    mapping(AgentType => uint256) public maxAgentsPerType;
    mapping(AgentType => uint256) public currentAgentsPerType;

    // ============================================
    // Events
    // ============================================
    
    event AgentRegistered(
        uint256 indexed agentId,
        address indexed agentAddress,
        AgentType agentType,
        string name
    );
    
    event AgentStatusChanged(
        uint256 indexed agentId,
        AgentStatus oldStatus,
        AgentStatus newStatus
    );
    
    event AgentPerformanceUpdated(
        uint256 indexed agentId,
        uint256 totalExecutions,
        int256 totalPnL,
        uint256 riskScore
    );
    
    event ProtocolWhitelisted(address indexed protocol, bool status);
    event AgentExecutionRecorded(uint256 indexed agentId, bool success, int256 pnl);

    // ============================================
    // Constructor
    // ============================================
    
    constructor() {
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(REGISTRAR_ROLE, msg.sender);
        _grantRole(RISK_MANAGER_ROLE, msg.sender);
        
        // Set default max agents per type
        maxAgentsPerType[AgentType.YIELD_OPTIMIZER] = 5;
        maxAgentsPerType[AgentType.ARBITRAGE_HUNTER] = 3;
        maxAgentsPerType[AgentType.LIQUIDATION_PROTECTOR] = 2;
        maxAgentsPerType[AgentType.REBALANCER] = 3;
        maxAgentsPerType[AgentType.GAS_OPTIMIZER] = 2;
        maxAgentsPerType[AgentType.RISK_MANAGER] = 1;
    }

    // ============================================
    // Agent Registration
    // ============================================
    
    /**
     * @notice Register a new agent
     */
    function registerAgent(
        address agentAddress,
        AgentType agentType,
        string calldata name,
        string calldata description,
        string calldata modelVersion,
        uint256 maxPositionSize,
        uint256 maxDailyVolume
    ) external onlyRole(REGISTRAR_ROLE) returns (uint256 agentId) {
        require(agentAddress != address(0), "Invalid address");
        require(agentIdByAddress[agentAddress] == 0, "Agent already registered");
        require(
            currentAgentsPerType[agentType] < maxAgentsPerType[agentType],
            "Max agents of this type reached"
        );
        
        agentCount++;
        agentId = agentCount;
        
        agents[agentId] = Agent({
            id: agentId,
            agentAddress: agentAddress,
            owner: msg.sender,
            agentType: agentType,
            status: AgentStatus.PENDING,
            name: name,
            description: description,
            modelVersion: modelVersion,
            totalExecutions: 0,
            successfulExecutions: 0,
            totalValueManaged: 0,
            totalPnL: 0,
            maxDrawdown: 0,
            sharpeRatio: 0,
            riskScore: 50,  // Start at neutral risk
            maxPositionSize: maxPositionSize,
            maxDailyVolume: maxDailyVolume,
            dailyVolumeUsed: 0,
            lastVolumeReset: block.timestamp,
            registeredAt: block.timestamp,
            lastActiveAt: 0
        });
        
        agentIdByAddress[agentAddress] = agentId;
        currentAgentsPerType[agentType]++;
        
        emit AgentRegistered(agentId, agentAddress, agentType, name);
        
        return agentId;
    }
    
    /**
     * @notice Activate a pending agent
     */
    function activateAgent(uint256 agentId) external onlyRole(REGISTRAR_ROLE) {
        Agent storage agent = agents[agentId];
        require(agent.status == AgentStatus.PENDING, "Agent not pending");
        
        agent.status = AgentStatus.ACTIVE;
        activeAgentIds.push(agentId);
        
        emit AgentStatusChanged(agentId, AgentStatus.PENDING, AgentStatus.ACTIVE);
    }
    
    /**
     * @notice Suspend an agent
     */
    function suspendAgent(uint256 agentId, string calldata reason) external {
        require(
            hasRole(REGISTRAR_ROLE, msg.sender) || hasRole(RISK_MANAGER_ROLE, msg.sender),
            "Not authorized"
        );
        
        Agent storage agent = agents[agentId];
        require(agent.status == AgentStatus.ACTIVE, "Agent not active");
        
        AgentStatus oldStatus = agent.status;
        agent.status = AgentStatus.SUSPENDED;
        
        _removeFromActiveList(agentId);
        
        emit AgentStatusChanged(agentId, oldStatus, AgentStatus.SUSPENDED);
    }
    
    /**
     * @notice Reactivate a suspended agent
     */
    function reactivateAgent(uint256 agentId) external onlyRole(REGISTRAR_ROLE) {
        Agent storage agent = agents[agentId];
        require(agent.status == AgentStatus.SUSPENDED, "Agent not suspended");
        
        agent.status = AgentStatus.ACTIVE;
        activeAgentIds.push(agentId);
        
        emit AgentStatusChanged(agentId, AgentStatus.SUSPENDED, AgentStatus.ACTIVE);
    }
    
    /**
     * @notice Permanently retire an agent
     */
    function retireAgent(uint256 agentId) external onlyRole(REGISTRAR_ROLE) {
        Agent storage agent = agents[agentId];
        require(agent.status != AgentStatus.RETIRED, "Already retired");
        
        AgentStatus oldStatus = agent.status;
        agent.status = AgentStatus.RETIRED;
        
        if (oldStatus == AgentStatus.ACTIVE) {
            _removeFromActiveList(agentId);
        }
        
        currentAgentsPerType[agent.agentType]--;
        
        emit AgentStatusChanged(agentId, oldStatus, AgentStatus.RETIRED);
    }
    
    function _removeFromActiveList(uint256 agentId) internal {
        for (uint256 i = 0; i < activeAgentIds.length; i++) {
            if (activeAgentIds[i] == agentId) {
                activeAgentIds[i] = activeAgentIds[activeAgentIds.length - 1];
                activeAgentIds.pop();
                break;
            }
        }
    }

    // ============================================
    // Performance Tracking
    // ============================================
    
    /**
     * @notice Record an execution by an agent
     */
    function recordExecution(
        uint256 agentId,
        string calldata strategyType,
        uint256 amount,
        bool success,
        int256 pnl,
        bytes32 reasoningHash
    ) external onlyRole(REGISTRAR_ROLE) {
        Agent storage agent = agents[agentId];
        require(agent.status == AgentStatus.ACTIVE, "Agent not active");
        
        // Update metrics
        agent.totalExecutions++;
        if (success) {
            agent.successfulExecutions++;
        }
        agent.totalPnL += pnl;
        agent.totalValueManaged += amount;
        agent.lastActiveAt = block.timestamp;
        
        // Check and reset daily volume
        if (block.timestamp - agent.lastVolumeReset >= 1 days) {
            agent.dailyVolumeUsed = 0;
            agent.lastVolumeReset = block.timestamp;
        }
        agent.dailyVolumeUsed += amount;
        
        // Record execution
        agentExecutionHistory[agentId].push(AgentExecution({
            agentId: agentId,
            timestamp: block.timestamp,
            strategyType: strategyType,
            amount: amount,
            success: success,
            pnl: pnl,
            reasoningHash: reasoningHash
        }));
        
        emit AgentExecutionRecorded(agentId, success, pnl);
    }
    
    /**
     * @notice Update agent risk metrics (called by risk manager)
     */
    function updateRiskMetrics(
        uint256 agentId,
        uint256 maxDrawdown,
        uint256 sharpeRatio,
        uint256 riskScore
    ) external onlyRole(RISK_MANAGER_ROLE) {
        Agent storage agent = agents[agentId];
        
        agent.maxDrawdown = maxDrawdown;
        agent.sharpeRatio = sharpeRatio;
        agent.riskScore = riskScore;
        
        // Auto-suspend high-risk agents
        if (riskScore > 80) {
            if (agent.status == AgentStatus.ACTIVE) {
                agent.status = AgentStatus.SUSPENDED;
                _removeFromActiveList(agentId);
                emit AgentStatusChanged(agentId, AgentStatus.ACTIVE, AgentStatus.SUSPENDED);
            }
        }
        
        emit AgentPerformanceUpdated(
            agentId,
            agent.totalExecutions,
            agent.totalPnL,
            riskScore
        );
    }

    // ============================================
    // Protocol Whitelist
    // ============================================
    
    /**
     * @notice Add or remove a protocol from whitelist
     */
    function setProtocolWhitelist(address protocol, bool whitelisted) external onlyRole(REGISTRAR_ROLE) {
        require(protocol != address(0), "Invalid protocol");
        
        if (whitelisted && !whitelistedProtocols[protocol]) {
            protocolList.push(protocol);
        }
        
        whitelistedProtocols[protocol] = whitelisted;
        emit ProtocolWhitelisted(protocol, whitelisted);
    }
    
    /**
     * @notice Check if agent can interact with a protocol
     */
    function canAgentInteract(uint256 agentId, address protocol) external view returns (bool) {
        Agent storage agent = agents[agentId];
        return agent.status == AgentStatus.ACTIVE && whitelistedProtocols[protocol];
    }

    // ============================================
    // Limit Management
    // ============================================
    
    /**
     * @notice Update agent limits
     */
    function updateAgentLimits(
        uint256 agentId,
        uint256 maxPositionSize,
        uint256 maxDailyVolume
    ) external onlyRole(RISK_MANAGER_ROLE) {
        Agent storage agent = agents[agentId];
        agent.maxPositionSize = maxPositionSize;
        agent.maxDailyVolume = maxDailyVolume;
    }
    
    /**
     * @notice Check if agent is within limits
     */
    function checkAgentLimits(uint256 agentId, uint256 amount) external view returns (bool withinLimits, string memory reason) {
        Agent storage agent = agents[agentId];
        
        if (agent.status != AgentStatus.ACTIVE) {
            return (false, "Agent not active");
        }
        
        if (amount > agent.maxPositionSize) {
            return (false, "Exceeds max position size");
        }
        
        // Check daily volume (accounting for potential reset)
        uint256 currentDailyVolume = agent.dailyVolumeUsed;
        if (block.timestamp - agent.lastVolumeReset >= 1 days) {
            currentDailyVolume = 0;
        }
        
        if (currentDailyVolume + amount > agent.maxDailyVolume) {
            return (false, "Exceeds daily volume limit");
        }
        
        return (true, "");
    }

    // ============================================
    // View Functions
    // ============================================
    
    function getAgent(uint256 agentId) external view returns (Agent memory) {
        return agents[agentId];
    }
    
    function getAgentByAddress(address agentAddress) external view returns (Agent memory) {
        uint256 agentId = agentIdByAddress[agentAddress];
        require(agentId != 0, "Agent not found");
        return agents[agentId];
    }
    
    function getActiveAgents() external view returns (uint256[] memory) {
        return activeAgentIds;
    }
    
    function getAgentExecutions(uint256 agentId, uint256 limit) external view returns (AgentExecution[] memory) {
        AgentExecution[] storage history = agentExecutionHistory[agentId];
        uint256 count = history.length;
        
        if (limit > count) {
            limit = count;
        }
        
        AgentExecution[] memory result = new AgentExecution[](limit);
        for (uint256 i = 0; i < limit; i++) {
            result[i] = history[count - 1 - i];  // Most recent first
        }
        
        return result;
    }
    
    function getWhitelistedProtocols() external view returns (address[] memory) {
        return protocolList;
    }
    
    function getAgentSuccessRate(uint256 agentId) external view returns (uint256) {
        Agent storage agent = agents[agentId];
        if (agent.totalExecutions == 0) return 0;
        return (agent.successfulExecutions * 10000) / agent.totalExecutions;
    }
}
