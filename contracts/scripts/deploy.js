// Smart Contract Deployment Script
const { ethers } = require("hardhat");
const fs = require("fs");
const path = require("path");

async function main() {
  console.log("Starting deployment...\n");

  const [deployer] = await ethers.getSigners();
  console.log("Deploying contracts with account:", deployer.address);
  console.log("Account balance:", (await ethers.provider.getBalance(deployer.address)).toString());
  console.log();

  // Deploy addresses storage
  const deployedAddresses = {};

  // ===========================================
  // 1. Deploy Mock USDC (for testing only)
  // ===========================================
  console.log("1. Deploying Mock USDC...");
  const MockERC20 = await ethers.getContractFactory("MockERC20");
  const usdc = await MockERC20.deploy("USD Coin", "USDC", 6);
  await usdc.waitForDeployment();
  deployedAddresses.USDC = await usdc.getAddress();
  console.log("   Mock USDC deployed to:", deployedAddresses.USDC);

  // Mint some USDC for testing
  await usdc.mint(deployer.address, ethers.parseUnits("1000000", 6)); // 1M USDC
  console.log("   Minted 1,000,000 USDC to deployer");
  console.log();

  // ===========================================
  // 2. Deploy Agent Registry
  // ===========================================
  console.log("2. Deploying Agent Registry...");
  const AgentRegistry = await ethers.getContractFactory("AgentRegistry");
  const registry = await AgentRegistry.deploy();
  await registry.waitForDeployment();
  deployedAddresses.AgentRegistry = await registry.getAddress();
  console.log("   Agent Registry deployed to:", deployedAddresses.AgentRegistry);
  console.log();

  // ===========================================
  // 3. Deploy Strategy Vault
  // ===========================================
  console.log("3. Deploying Strategy Vault...");
  const approvalThreshold = ethers.parseUnits("50000", 6); // $50k threshold
  
  const StrategyVault = await ethers.getContractFactory("StrategyVault");
  const vault = await StrategyVault.deploy(
    deployedAddresses.USDC,
    "DeFi Agent Vault Shares",
    "DAVS",
    deployer.address, // fee recipient
    approvalThreshold
  );
  await vault.waitForDeployment();
  deployedAddresses.StrategyVault = await vault.getAddress();
  console.log("   Strategy Vault deployed to:", deployedAddresses.StrategyVault);
  console.log();

  // ===========================================
  // 4. Setup Roles
  // ===========================================
  console.log("4. Setting up roles...");
  
  // Get role hashes
  const AGENT_ROLE = await vault.AGENT_ROLE();
  const RISK_MANAGER_ROLE = await vault.RISK_MANAGER_ROLE();
  const EMERGENCY_ROLE = await vault.EMERGENCY_ROLE();

  // For testing, grant deployer all roles
  // In production, these would go to specific addresses
  await vault.grantRole(AGENT_ROLE, deployer.address);
  console.log("   Granted AGENT_ROLE to deployer");
  
  await vault.grantRole(RISK_MANAGER_ROLE, deployer.address);
  console.log("   Granted RISK_MANAGER_ROLE to deployer");
  
  await vault.grantRole(EMERGENCY_ROLE, deployer.address);
  console.log("   Granted EMERGENCY_ROLE to deployer");
  console.log();

  // ===========================================
  // 5. Register Initial Agents
  // ===========================================
  console.log("5. Registering initial agents...");
  
  // Register Yield Optimizer
  await registry.registerAgent(
    deployer.address, // agent address (would be different in production)
    0, // AgentType.YIELD_OPTIMIZER
    "Yield Optimizer v1",
    "Optimizes yield across lending protocols",
    "gpt-4-turbo-preview"
  );
  console.log("   Registered Yield Optimizer agent");

  // Register Arbitrage Hunter
  await registry.registerAgent(
    deployer.address,
    1, // AgentType.ARBITRAGE_HUNTER
    "Arbitrage Hunter v1",
    "Detects and executes arbitrage opportunities",
    "gpt-4-turbo-preview"
  );
  console.log("   Registered Arbitrage Hunter agent");

  // Register Risk Manager
  await registry.registerAgent(
    deployer.address,
    5, // AgentType.RISK_MANAGER
    "Risk Manager v1",
    "Oversees all agent decisions and enforces limits",
    "gpt-4-turbo-preview"
  );
  console.log("   Registered Risk Manager agent");
  console.log();

  // ===========================================
  // 6. Whitelist Protocols (for testing)
  // ===========================================
  console.log("6. Whitelisting protocols...");
  
  // These would be real protocol addresses in production
  const mockProtocols = [
    "0x0000000000000000000000000000000000000001", // Mock Aave
    "0x0000000000000000000000000000000000000002", // Mock Compound
    "0x0000000000000000000000000000000000000003", // Mock Uniswap
  ];

  for (const protocol of mockProtocols) {
    await registry.whitelistProtocol(protocol, true);
  }
  console.log("   Whitelisted", mockProtocols.length, "mock protocols");
  console.log();

  // ===========================================
  // 7. Initial Deposit (for testing)
  // ===========================================
  console.log("7. Making initial deposit...");
  const initialDeposit = ethers.parseUnits("100000", 6); // $100k
  
  await usdc.approve(deployedAddresses.StrategyVault, initialDeposit);
  await vault.deposit(initialDeposit, deployer.address);
  
  const shares = await vault.balanceOf(deployer.address);
  console.log("   Deposited $100,000 USDC");
  console.log("   Received", ethers.formatUnits(shares, 6), "vault shares");
  console.log();

  // ===========================================
  // 8. Save Deployment Info
  // ===========================================
  console.log("8. Saving deployment info...");
  
  const deploymentInfo = {
    network: (await ethers.provider.getNetwork()).name,
    chainId: (await ethers.provider.getNetwork()).chainId.toString(),
    deployer: deployer.address,
    timestamp: new Date().toISOString(),
    contracts: deployedAddresses,
    roles: {
      AGENT_ROLE: AGENT_ROLE,
      RISK_MANAGER_ROLE: RISK_MANAGER_ROLE,
      EMERGENCY_ROLE: EMERGENCY_ROLE,
    },
  };

  const deploymentPath = path.join(__dirname, "../deployments");
  if (!fs.existsSync(deploymentPath)) {
    fs.mkdirSync(deploymentPath, { recursive: true });
  }

  const filename = `deployment-${deploymentInfo.chainId}-${Date.now()}.json`;
  fs.writeFileSync(
    path.join(deploymentPath, filename),
    JSON.stringify(deploymentInfo, null, 2)
  );
  console.log("   Saved to:", path.join(deploymentPath, filename));

  // Also save latest deployment
  fs.writeFileSync(
    path.join(deploymentPath, "latest.json"),
    JSON.stringify(deploymentInfo, null, 2)
  );
  console.log("   Updated latest.json");
  console.log();

  // ===========================================
  // Summary
  // ===========================================
  console.log("===========================================");
  console.log("Deployment Complete!");
  console.log("===========================================");
  console.log();
  console.log("Contract Addresses:");
  console.log("  USDC (Mock):      ", deployedAddresses.USDC);
  console.log("  Agent Registry:   ", deployedAddresses.AgentRegistry);
  console.log("  Strategy Vault:   ", deployedAddresses.StrategyVault);
  console.log();
  console.log("Update your .env file with:");
  console.log(`  VAULT_ADDRESS=${deployedAddresses.StrategyVault}`);
  console.log(`  REGISTRY_ADDRESS=${deployedAddresses.AgentRegistry}`);
  console.log();
  console.log("===========================================");
}

main()
  .then(() => process.exit(0))
  .catch((error) => {
    console.error(error);
    process.exit(1);
  });
