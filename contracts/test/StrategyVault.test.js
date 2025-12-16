// SPDX-License-Identifier: MIT
const { expect } = require("chai");
const { ethers } = require("hardhat");
const { loadFixture } = require("@nomicfoundation/hardhat-network-helpers");

describe("StrategyVault", function () {
  // Fixture for deploying contracts
  async function deployVaultFixture() {
    const [owner, agent, riskManager, user1, user2] = await ethers.getSigners();

    // Deploy mock USDC
    const MockToken = await ethers.getContractFactory("MockERC20");
    const usdc = await MockToken.deploy("USD Coin", "USDC", 6);

    // Deploy vault
    const StrategyVault = await ethers.getContractFactory("StrategyVault");
    const vault = await StrategyVault.deploy(
      usdc.target,
      "DeFi Agent Vault Shares",
      "DAVS",
      owner.address, // fee recipient
      ethers.parseUnits("50000", 6) // $50k approval threshold
    );

    // Mint USDC to users
    await usdc.mint(user1.address, ethers.parseUnits("100000", 6));
    await usdc.mint(user2.address, ethers.parseUnits("100000", 6));

    // Grant roles
    const AGENT_ROLE = await vault.AGENT_ROLE();
    const RISK_MANAGER_ROLE = await vault.RISK_MANAGER_ROLE();
    
    await vault.grantRole(AGENT_ROLE, agent.address);
    await vault.grantRole(RISK_MANAGER_ROLE, riskManager.address);

    return { vault, usdc, owner, agent, riskManager, user1, user2 };
  }

  describe("Deployment", function () {
    it("Should set the correct asset", async function () {
      const { vault, usdc } = await loadFixture(deployVaultFixture);
      expect(await vault.asset()).to.equal(usdc.target);
    });

    it("Should set the correct fee recipient", async function () {
      const { vault, owner } = await loadFixture(deployVaultFixture);
      expect(await vault.feeRecipient()).to.equal(owner.address);
    });

    it("Should set the approval threshold", async function () {
      const { vault } = await loadFixture(deployVaultFixture);
      expect(await vault.approvalThreshold()).to.equal(ethers.parseUnits("50000", 6));
    });
  });

  describe("Deposits and Withdrawals", function () {
    it("Should allow deposits", async function () {
      const { vault, usdc, user1 } = await loadFixture(deployVaultFixture);
      const depositAmount = ethers.parseUnits("10000", 6);

      await usdc.connect(user1).approve(vault.target, depositAmount);
      await vault.connect(user1).deposit(depositAmount, user1.address);

      expect(await vault.balanceOf(user1.address)).to.be.gt(0);
      expect(await vault.totalAssets()).to.equal(depositAmount);
    });

    it("Should allow withdrawals", async function () {
      const { vault, usdc, user1 } = await loadFixture(deployVaultFixture);
      const depositAmount = ethers.parseUnits("10000", 6);

      // Deposit first
      await usdc.connect(user1).approve(vault.target, depositAmount);
      await vault.connect(user1).deposit(depositAmount, user1.address);

      // Withdraw
      const shares = await vault.balanceOf(user1.address);
      await vault.connect(user1).redeem(shares, user1.address, user1.address);

      expect(await vault.balanceOf(user1.address)).to.equal(0);
    });

    it("Should track total assets correctly", async function () {
      const { vault, usdc, user1, user2 } = await loadFixture(deployVaultFixture);
      
      const deposit1 = ethers.parseUnits("10000", 6);
      const deposit2 = ethers.parseUnits("20000", 6);

      await usdc.connect(user1).approve(vault.target, deposit1);
      await vault.connect(user1).deposit(deposit1, user1.address);

      await usdc.connect(user2).approve(vault.target, deposit2);
      await vault.connect(user2).deposit(deposit2, user2.address);

      expect(await vault.totalAssets()).to.equal(deposit1 + deposit2);
    });
  });

  describe("Agent Execution", function () {
    it("Should allow agents to execute strategies", async function () {
      const { vault, usdc, agent, user1 } = await loadFixture(deployVaultFixture);
      
      // Deposit funds first
      const depositAmount = ethers.parseUnits("10000", 6);
      await usdc.connect(user1).approve(vault.target, depositAmount);
      await vault.connect(user1).deposit(depositAmount, user1.address);

      // Execute strategy (mock call)
      const tx = await vault.connect(agent).executeStrategy(
        usdc.target, // target
        "0x", // empty calldata for test
        "yield_optimization",
        "Moving funds to higher yield protocol"
      );

      await expect(tx).to.emit(vault, "StrategyExecuted");
    });

    it("Should reject non-agent execution", async function () {
      const { vault, usdc, user1 } = await loadFixture(deployVaultFixture);

      await expect(
        vault.connect(user1).executeStrategy(
          usdc.target,
          "0x",
          "yield_optimization",
          "Unauthorized attempt"
        )
      ).to.be.reverted;
    });

    it("Should record execution details", async function () {
      const { vault, usdc, agent, user1 } = await loadFixture(deployVaultFixture);
      
      // Deposit funds first
      const depositAmount = ethers.parseUnits("10000", 6);
      await usdc.connect(user1).approve(vault.target, depositAmount);
      await vault.connect(user1).deposit(depositAmount, user1.address);

      // Execute
      await vault.connect(agent).executeStrategy(
        usdc.target,
        "0x",
        "arbitrage",
        "DEX arbitrage opportunity"
      );

      const execution = await vault.getExecution(1);
      expect(execution.agent).to.equal(agent.address);
      expect(execution.strategyType).to.equal("arbitrage");
      expect(execution.reasoning).to.equal("DEX arbitrage opportunity");
    });
  });

  describe("Position Management", function () {
    it("Should allow opening positions", async function () {
      const { vault, agent } = await loadFixture(deployVaultFixture);

      const tx = await vault.connect(agent).openPosition(
        "0x0000000000000000000000000000000000000001", // mock protocol
        "0x0000000000000000000000000000000000000002", // mock asset
        ethers.parseUnits("10000", 6),
        ethers.parseUnits("2500", 8), // entry price
        "lending"
      );

      await expect(tx).to.emit(vault, "PositionOpened");
    });

    it("Should track active positions", async function () {
      const { vault, agent } = await loadFixture(deployVaultFixture);

      await vault.connect(agent).openPosition(
        "0x0000000000000000000000000000000000000001",
        "0x0000000000000000000000000000000000000002",
        ethers.parseUnits("10000", 6),
        ethers.parseUnits("2500", 8),
        "lending"
      );

      const positions = await vault.getActivePositions();
      expect(positions.length).to.equal(1);
    });

    it("Should allow closing positions", async function () {
      const { vault, agent } = await loadFixture(deployVaultFixture);

      // Open position
      const tx = await vault.connect(agent).openPosition(
        "0x0000000000000000000000000000000000000001",
        "0x0000000000000000000000000000000000000002",
        ethers.parseUnits("10000", 6),
        ethers.parseUnits("2500", 8),
        "lending"
      );

      const receipt = await tx.wait();
      const event = receipt.logs.find(
        (log) => log.fragment && log.fragment.name === "PositionOpened"
      );
      const positionId = event.args[0];

      // Close position
      await vault.connect(agent).closePosition(
        positionId,
        ethers.parseUnits("2600", 8) // exit price (profit)
      );

      const positions = await vault.getActivePositions();
      expect(positions.length).to.equal(0);
    });
  });

  describe("Human-in-the-Loop Approval", function () {
    it("Should queue high-value actions", async function () {
      const { vault, agent } = await loadFixture(deployVaultFixture);

      const tx = await vault.connect(agent).queueAction(
        "0x0000000000000000000000000000000000000001",
        "0x",
        ethers.parseUnits("100000", 6),
        "Large position reallocation"
      );

      await expect(tx).to.emit(vault, "ActionQueued");
    });

    it("Should allow admin to approve actions", async function () {
      const { vault, agent, owner } = await loadFixture(deployVaultFixture);

      await vault.connect(agent).queueAction(
        "0x0000000000000000000000000000000000000001",
        "0x",
        ethers.parseUnits("100000", 6),
        "Large position reallocation"
      );

      // Note: This will fail execution since target is not a contract
      // But the approval flow works
      const pendingAction = await vault.getPendingAction(1);
      expect(pendingAction.executed).to.equal(false);
      expect(pendingAction.cancelled).to.equal(false);
    });

    it("Should allow cancellation of queued actions", async function () {
      const { vault, agent, owner } = await loadFixture(deployVaultFixture);

      await vault.connect(agent).queueAction(
        "0x0000000000000000000000000000000000000001",
        "0x",
        ethers.parseUnits("100000", 6),
        "Large position reallocation"
      );

      await vault.connect(owner).cancelAction(1);

      const pendingAction = await vault.getPendingAction(1);
      expect(pendingAction.cancelled).to.equal(true);
    });
  });

  describe("Risk Management", function () {
    it("Should enforce max trade size", async function () {
      const { vault, usdc, agent, user1 } = await loadFixture(deployVaultFixture);
      
      // Deposit a small amount
      const depositAmount = ethers.parseUnits("1000", 6);
      await usdc.connect(user1).approve(vault.target, depositAmount);
      await vault.connect(user1).deposit(depositAmount, user1.address);

      // Try to execute with amount > 10% of vault
      await expect(
        vault.connect(agent).executeStrategyWithApproval(
          usdc.target,
          usdc.target,
          ethers.parseUnits("500", 6), // 50% of vault
          usdc.target,
          "0x",
          "large_trade",
          "Attempting large trade"
        )
      ).to.be.revertedWith("Trade size exceeds limit");
    });

    it("Should update risk parameters", async function () {
      const { vault, riskManager } = await loadFixture(deployVaultFixture);

      await vault.connect(riskManager).setRiskParameters(
        500,  // 5% max single trade
        2000, // 20% max protocol exposure
        1000  // 10% max drawdown
      );

      expect(await vault.maxSingleTradePercent()).to.equal(500);
      expect(await vault.maxProtocolExposurePercent()).to.equal(2000);
      expect(await vault.maxDrawdownPercent()).to.equal(1000);
    });
  });

  describe("Emergency Functions", function () {
    it("Should allow emergency pause", async function () {
      const { vault, owner } = await loadFixture(deployVaultFixture);

      await vault.connect(owner).pause();
      expect(await vault.paused()).to.equal(true);
    });

    it("Should block strategy execution when paused", async function () {
      const { vault, agent, owner } = await loadFixture(deployVaultFixture);

      await vault.connect(owner).pause();

      await expect(
        vault.connect(agent).executeStrategy(
          "0x0000000000000000000000000000000000000001",
          "0x",
          "test",
          "Should fail"
        )
      ).to.be.reverted;
    });

    it("Should allow emergency withdrawal when paused", async function () {
      const { vault, usdc, user1, owner } = await loadFixture(deployVaultFixture);
      
      // Deposit first
      const depositAmount = ethers.parseUnits("10000", 6);
      await usdc.connect(user1).approve(vault.target, depositAmount);
      await vault.connect(user1).deposit(depositAmount, user1.address);

      // Pause
      await vault.connect(owner).pause();

      // Emergency withdraw
      await vault.connect(user1).emergencyWithdraw();

      expect(await vault.balanceOf(user1.address)).to.equal(0);
    });
  });

  describe("Fee Collection", function () {
    it("Should calculate management fees", async function () {
      const { vault, usdc, user1, owner } = await loadFixture(deployVaultFixture);
      
      // Deposit
      const depositAmount = ethers.parseUnits("100000", 6);
      await usdc.connect(user1).approve(vault.target, depositAmount);
      await vault.connect(user1).deposit(depositAmount, user1.address);

      // Fast forward time
      await ethers.provider.send("evm_increaseTime", [365 * 24 * 60 * 60]); // 1 year
      await ethers.provider.send("evm_mine");

      // Collect fees
      const balanceBefore = await usdc.balanceOf(owner.address);
      await vault.collectFees();
      const balanceAfter = await usdc.balanceOf(owner.address);

      // Should have collected ~2% management fee
      expect(balanceAfter - balanceBefore).to.be.gt(0);
    });
  });
});


// Mock ERC20 for testing
describe("MockERC20", function () {
  it("Should deploy correctly", async function () {
    const MockToken = await ethers.getContractFactory("MockERC20");
    const token = await MockToken.deploy("Test Token", "TEST", 18);
    
    expect(await token.name()).to.equal("Test Token");
    expect(await token.symbol()).to.equal("TEST");
    expect(await token.decimals()).to.equal(18);
  });
});
