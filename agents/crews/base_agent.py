"""
Base Agent
==========
Base class for all DeFi strategy agents with LLM reasoning capabilities.
"""

import asyncio
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional, List, Dict, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
import hashlib
import json

from loguru import logger
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from langchain.schema import HumanMessage, SystemMessage, AIMessage
from pydantic import BaseModel, Field

from config.settings import settings


class AgentStatus(str, Enum):
    """Agent operational status."""
    IDLE = "idle"
    ANALYZING = "analyzing"
    EXECUTING = "executing"
    WAITING_APPROVAL = "waiting_approval"
    ERROR = "error"
    PAUSED = "paused"


class DecisionType(str, Enum):
    """Type of decision made by agent."""
    EXECUTE = "execute"
    HOLD = "hold"
    QUEUE_FOR_APPROVAL = "queue_for_approval"
    ALERT = "alert"
    VETO = "veto"


@dataclass
class MarketContext:
    """Current market conditions for decision making."""
    timestamp: datetime
    eth_price_usd: float
    gas_price_gwei: float
    total_tvl_usd: float
    market_sentiment: str  # "bullish", "bearish", "neutral"
    volatility_index: float
    protocol_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentDecision:
    """Decision made by an agent."""
    agent_id: str
    agent_type: str
    decision_type: DecisionType
    action: Optional[str]
    target_protocol: Optional[str]
    amount: Optional[float]
    expected_outcome: str
    reasoning: str
    confidence: float  # 0-1
    risk_score: int  # 0-100
    timestamp: datetime
    context_hash: str  # Hash of market context
    requires_approval: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "decision_type": self.decision_type.value,
            "action": self.action,
            "target_protocol": self.target_protocol,
            "amount": self.amount,
            "expected_outcome": self.expected_outcome,
            "reasoning": self.reasoning,
            "confidence": self.confidence,
            "risk_score": self.risk_score,
            "timestamp": self.timestamp.isoformat(),
            "context_hash": self.context_hash,
            "requires_approval": self.requires_approval,
        }
    
    def get_reasoning_hash(self) -> str:
        """Get hash of reasoning for on-chain storage."""
        content = json.dumps({
            "reasoning": self.reasoning,
            "context_hash": self.context_hash,
            "timestamp": self.timestamp.isoformat(),
        }, sort_keys=True)
        return hashlib.sha256(content.encode()).hexdigest()


class AgentMemory:
    """Agent memory for storing past decisions and learning."""
    
    def __init__(self, agent_id: str, max_history: int = 100):
        self.agent_id = agent_id
        self.max_history = max_history
        self.decisions: List[AgentDecision] = []
        self.performance_metrics: Dict[str, float] = {}
        self.learned_patterns: List[str] = []
    
    def add_decision(self, decision: AgentDecision):
        """Add a decision to memory."""
        self.decisions.append(decision)
        if len(self.decisions) > self.max_history:
            self.decisions.pop(0)
    
    def get_recent_decisions(self, n: int = 10) -> List[AgentDecision]:
        """Get most recent decisions."""
        return self.decisions[-n:]
    
    def get_success_rate(self) -> float:
        """Calculate success rate of past decisions."""
        if not self.decisions:
            return 0.0
        successful = sum(1 for d in self.decisions if d.decision_type == DecisionType.EXECUTE)
        return successful / len(self.decisions)
    
    def get_context_summary(self) -> str:
        """Get summary of recent decisions for context."""
        recent = self.get_recent_decisions(5)
        if not recent:
            return "No recent decisions."
        
        summary = []
        for d in recent:
            summary.append(
                f"- [{d.timestamp.strftime('%Y-%m-%d %H:%M')}] "
                f"{d.action or 'HOLD'} on {d.target_protocol or 'N/A'}: "
                f"{d.expected_outcome[:100]}..."
            )
        return "\n".join(summary)


class BaseAgent(ABC):
    """
    Base class for all DeFi strategy agents.
    
    Provides:
    - LLM integration for reasoning
    - Decision logging and explainability
    - Memory for past decisions
    - Risk assessment framework
    """
    
    def __init__(
        self,
        agent_id: str,
        agent_type: str,
        description: str,
        risk_tolerance: str = "medium",
    ):
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.description = description
        self.risk_tolerance = risk_tolerance
        self.status = AgentStatus.IDLE
        self.memory = AgentMemory(agent_id)
        self.last_execution = None
        
        # Initialize LLM
        self._init_llm()
        
        # System prompt for the agent
        self.system_prompt = self._build_system_prompt()
        
        logger.info(f"Initialized {agent_type} agent: {agent_id}")
    
    def _init_llm(self):
        """Initialize the LLM for reasoning."""
        if settings.USE_LOCAL_LLM:
            # For local LLM deployment (Ollama, etc.)
            from langchain_community.llms import Ollama
            self.llm = Ollama(
                base_url=settings.LOCAL_LLM_URL,
                model=settings.LOCAL_LLM_MODEL,
            )
        else:
            # OpenAI
            self.llm = ChatOpenAI(
                model=settings.OPENAI_MODEL,
                temperature=settings.OPENAI_TEMPERATURE,
                max_tokens=settings.MAX_TOKENS,
                api_key=settings.OPENAI_API_KEY,
            )
    
    def _build_system_prompt(self) -> str:
        """Build the system prompt for this agent."""
        return f"""You are a {self.agent_type} agent in a DeFi strategy execution framework.

Agent ID: {self.agent_id}
Agent Type: {self.agent_type}
Description: {self.description}
Risk Tolerance: {self.risk_tolerance}

Your role is to analyze market conditions and make strategic decisions about DeFi protocol interactions. You must:

1. ANALYZE: Carefully evaluate the provided market data and context
2. REASON: Explain your thought process clearly and logically
3. DECIDE: Make a clear decision (EXECUTE, HOLD, or ALERT)
4. JUSTIFY: Provide detailed reasoning for your decision

IMPORTANT GUIDELINES:
- Always prioritize capital preservation over returns
- Consider gas costs in all calculations
- Never recommend actions that exceed risk parameters
- Be transparent about uncertainty and confidence levels
- Consider correlation and concentration risks
- Factor in smart contract risks for each protocol

Your decisions will be logged on-chain for transparency and accountability.

Risk Parameters:
- Maximum single trade: {settings.MAX_SINGLE_TRADE_PERCENT * 100}% of portfolio
- Maximum protocol exposure: {settings.MAX_PROTOCOL_EXPOSURE * 100}%
- Maximum drawdown tolerance: {settings.MAX_DRAWDOWN_PERCENT * 100}%
- Minimum health factor for lending: {settings.MIN_HEALTH_FACTOR}

Always structure your response as valid JSON with the following fields:
- decision: "EXECUTE" | "HOLD" | "QUEUE_FOR_APPROVAL" | "ALERT"
- action: Description of the action (if EXECUTE)
- target_protocol: Protocol to interact with (if applicable)
- amount_usd: Amount in USD (if applicable)
- expected_outcome: What you expect to happen
- reasoning: Detailed explanation of your decision
- confidence: Your confidence level (0.0 to 1.0)
- risk_score: Risk assessment (0 to 100, higher = riskier)
- warnings: Any warnings or concerns (array of strings)
"""
    
    async def analyze(self, context: MarketContext) -> AgentDecision:
        """
        Analyze market conditions and make a decision.
        
        Args:
            context: Current market context
            
        Returns:
            AgentDecision with reasoning
        """
        self.status = AgentStatus.ANALYZING
        
        try:
            # Build analysis prompt
            analysis_prompt = self._build_analysis_prompt(context)
            
            # Get LLM response
            messages = [
                SystemMessage(content=self.system_prompt),
                HumanMessage(content=analysis_prompt),
            ]
            
            response = await self.llm.ainvoke(messages)
            
            # Parse response
            decision = self._parse_llm_response(response.content, context)
            
            # Store in memory
            self.memory.add_decision(decision)
            
            self.status = AgentStatus.IDLE
            return decision
            
        except Exception as e:
            logger.error(f"Agent {self.agent_id} analysis error: {e}")
            self.status = AgentStatus.ERROR
            
            # Return a HOLD decision on error
            return AgentDecision(
                agent_id=self.agent_id,
                agent_type=self.agent_type,
                decision_type=DecisionType.HOLD,
                action=None,
                target_protocol=None,
                amount=None,
                expected_outcome="Error during analysis - holding position",
                reasoning=f"Analysis failed with error: {str(e)}",
                confidence=0.0,
                risk_score=100,
                timestamp=datetime.utcnow(),
                context_hash=self._hash_context(context),
            )
    
    @abstractmethod
    def _build_analysis_prompt(self, context: MarketContext) -> str:
        """Build the analysis prompt specific to this agent type."""
        pass
    
    @abstractmethod
    async def execute(self, decision: AgentDecision) -> Tuple[bool, str]:
        """
        Execute a decision.
        
        Args:
            decision: The decision to execute
            
        Returns:
            Tuple of (success, result_message)
        """
        pass
    
    def _parse_llm_response(self, response: str, context: MarketContext) -> AgentDecision:
        """Parse LLM response into AgentDecision."""
        try:
            # Try to extract JSON from response
            import re
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                data = json.loads(json_match.group())
            else:
                raise ValueError("No JSON found in response")
            
            # Map decision string to enum
            decision_map = {
                "EXECUTE": DecisionType.EXECUTE,
                "HOLD": DecisionType.HOLD,
                "QUEUE_FOR_APPROVAL": DecisionType.QUEUE_FOR_APPROVAL,
                "ALERT": DecisionType.ALERT,
            }
            
            decision_type = decision_map.get(
                data.get("decision", "HOLD").upper(),
                DecisionType.HOLD
            )
            
            # Check if requires approval
            amount = data.get("amount_usd", 0)
            requires_approval = amount > settings.HUMAN_APPROVAL_THRESHOLD_USD
            
            if requires_approval and decision_type == DecisionType.EXECUTE:
                decision_type = DecisionType.QUEUE_FOR_APPROVAL
            
            return AgentDecision(
                agent_id=self.agent_id,
                agent_type=self.agent_type,
                decision_type=decision_type,
                action=data.get("action"),
                target_protocol=data.get("target_protocol"),
                amount=amount,
                expected_outcome=data.get("expected_outcome", ""),
                reasoning=data.get("reasoning", ""),
                confidence=float(data.get("confidence", 0.5)),
                risk_score=int(data.get("risk_score", 50)),
                timestamp=datetime.utcnow(),
                context_hash=self._hash_context(context),
                requires_approval=requires_approval,
            )
            
        except Exception as e:
            logger.warning(f"Failed to parse LLM response: {e}")
            # Return conservative HOLD decision
            return AgentDecision(
                agent_id=self.agent_id,
                agent_type=self.agent_type,
                decision_type=DecisionType.HOLD,
                action=None,
                target_protocol=None,
                amount=None,
                expected_outcome="Failed to parse LLM response",
                reasoning=f"Parse error: {str(e)}. Raw response: {response[:500]}",
                confidence=0.0,
                risk_score=75,
                timestamp=datetime.utcnow(),
                context_hash=self._hash_context(context),
            )
    
    def _hash_context(self, context: MarketContext) -> str:
        """Create hash of market context."""
        content = json.dumps({
            "timestamp": context.timestamp.isoformat(),
            "eth_price": context.eth_price_usd,
            "gas_price": context.gas_price_gwei,
            "tvl": context.total_tvl_usd,
        }, sort_keys=True)
        return hashlib.sha256(content.encode()).hexdigest()[:16]
    
    def get_status(self) -> Dict[str, Any]:
        """Get agent status summary."""
        return {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "status": self.status.value,
            "last_execution": self.last_execution.isoformat() if self.last_execution else None,
            "total_decisions": len(self.memory.decisions),
            "success_rate": self.memory.get_success_rate(),
        }
    
    def pause(self):
        """Pause agent execution."""
        self.status = AgentStatus.PAUSED
        logger.info(f"Agent {self.agent_id} paused")
    
    def resume(self):
        """Resume agent execution."""
        self.status = AgentStatus.IDLE
        logger.info(f"Agent {self.agent_id} resumed")
