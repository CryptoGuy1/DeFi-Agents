import { useState } from 'react';
import {
  Bot,
  TrendingUp,
  Zap,
  Shield,
  RefreshCw,
  Gauge,
  Play,
  Pause,
  Settings,
  ChevronRight,
  Brain,
  Clock,
  CheckCircle,
  XCircle,
  AlertTriangle,
  Eye,
} from 'lucide-react';
import { clsx } from 'clsx';

// Agent type configurations
const agentTypes = {
  yield_optimizer: {
    name: 'Yield Optimizer',
    icon: TrendingUp,
    color: 'green',
    description: 'Finds and allocates to highest yield opportunities across DeFi protocols',
  },
  arbitrage_hunter: {
    name: 'Arbitrage Hunter',
    icon: Zap,
    color: 'yellow',
    description: 'Detects and executes arbitrage opportunities across DEXes',
  },
  risk_manager: {
    name: 'Risk Manager',
    icon: Shield,
    color: 'blue',
    description: 'Oversees all agents and enforces risk limits with veto power',
  },
  liquidation_protector: {
    name: 'Liquidation Protector',
    icon: AlertTriangle,
    color: 'red',
    description: 'Monitors lending positions and prevents liquidation',
  },
  rebalancer: {
    name: 'Portfolio Rebalancer',
    icon: RefreshCw,
    color: 'purple',
    description: 'Maintains target portfolio allocation across protocols',
  },
  gas_optimizer: {
    name: 'Gas Optimizer',
    icon: Gauge,
    color: 'orange',
    description: 'Optimizes transaction timing for lower gas costs',
  },
};

// Mock agent data
const agents = [
  {
    id: 'yield_optimizer_001',
    type: 'yield_optimizer',
    status: 'active',
    model: 'gpt-4-turbo',
    successRate: 89,
    totalDecisions: 145,
    pnl: 5250,
    lastActive: '2 min ago',
    recentDecisions: [
      { time: '10:30', action: 'HOLD', reason: 'Gas costs exceed benefit', confidence: 0.72 },
      { time: '10:15', action: 'EXECUTE', reason: 'Reallocated to higher APY', confidence: 0.88 },
      { time: '10:00', action: 'HOLD', reason: 'Within optimal range', confidence: 0.91 },
    ],
    metrics: {
      avgConfidence: 0.84,
      avgResponseTime: '1.2s',
      vetoedDecisions: 3,
    },
  },
  {
    id: 'arbitrage_hunter_001',
    type: 'arbitrage_hunter',
    status: 'active',
    model: 'gpt-4-turbo',
    successRate: 76,
    totalDecisions: 523,
    pnl: 3120,
    lastActive: '30 sec ago',
    recentDecisions: [
      { time: '10:31', action: 'HOLD', reason: 'Spread too small (0.05%)', confidence: 0.65 },
      { time: '10:30', action: 'HOLD', reason: 'Gas exceeds profit', confidence: 0.78 },
      { time: '10:29', action: 'EXECUTE', reason: 'ETH/USDC arb +$45', confidence: 0.92 },
    ],
    metrics: {
      avgConfidence: 0.71,
      avgResponseTime: '0.8s',
      vetoedDecisions: 12,
    },
  },
  {
    id: 'risk_manager_001',
    type: 'risk_manager',
    status: 'active',
    model: 'gpt-4-turbo',
    successRate: 95,
    totalDecisions: 668,
    pnl: 0,
    lastActive: '1 min ago',
    recentDecisions: [
      { time: '10:30', action: 'APPROVED', reason: 'Within risk limits', confidence: 0.95 },
      { time: '10:28', action: 'VETOED', reason: 'Position too large', confidence: 0.88 },
      { time: '10:25', action: 'APPROVED', reason: 'Low risk score', confidence: 0.92 },
    ],
    metrics: {
      avgConfidence: 0.91,
      avgResponseTime: '0.5s',
      vetoedDecisions: 0,
    },
  },
  {
    id: 'liquidation_protector_001',
    type: 'liquidation_protector',
    status: 'paused',
    model: 'gpt-4-turbo',
    successRate: 100,
    totalDecisions: 23,
    pnl: -120,
    lastActive: '2 hours ago',
    recentDecisions: [
      { time: '08:30', action: 'EXECUTE', reason: 'Added collateral, HF: 1.3→2.1', confidence: 0.98 },
    ],
    metrics: {
      avgConfidence: 0.96,
      avgResponseTime: '0.3s',
      vetoedDecisions: 0,
    },
  },
];

export default function AgentsPage() {
  const [selectedAgent, setSelectedAgent] = useState<string | null>(null);
  const [filter, setFilter] = useState<'all' | 'active' | 'paused'>('all');

  const filteredAgents = agents.filter((agent) => {
    if (filter === 'all') return true;
    return agent.status === filter;
  });

  const selectedAgentData = agents.find((a) => a.id === selectedAgent);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">AI Agents</h1>
          <p className="text-gray-500 dark:text-gray-400">
            Manage and monitor your DeFi strategy agents
          </p>
        </div>
        <div className="flex items-center gap-3">
          <select
            value={filter}
            onChange={(e) => setFilter(e.target.value as any)}
            className="px-3 py-2 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg text-sm"
          >
            <option value="all">All Agents</option>
            <option value="active">Active</option>
            <option value="paused">Paused</option>
          </select>
          <button className="flex items-center gap-2 px-4 py-2 bg-violet-600 text-white rounded-lg hover:bg-violet-700 transition-colors">
            <Bot className="w-4 h-4" />
            Add Agent
          </button>
        </div>
      </div>

      {/* Agent Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {filteredAgents.map((agent) => {
          const typeConfig = agentTypes[agent.type as keyof typeof agentTypes];
          const Icon = typeConfig.icon;

          return (
            <div
              key={agent.id}
              onClick={() => setSelectedAgent(agent.id)}
              className={clsx(
                'card cursor-pointer transition-all hover:shadow-lg',
                selectedAgent === agent.id && 'ring-2 ring-violet-500'
              )}
            >
              <div className="flex items-start justify-between mb-4">
                <div className="flex items-center gap-3">
                  <div
                    className={clsx(
                      'p-2 rounded-lg',
                      `bg-${typeConfig.color}-100 dark:bg-${typeConfig.color}-900/30`
                    )}
                  >
                    <Icon
                      className={clsx('w-5 h-5', `text-${typeConfig.color}-500`)}
                    />
                  </div>
                  <div>
                    <h3 className="font-semibold text-gray-900 dark:text-white">
                      {typeConfig.name}
                    </h3>
                    <p className="text-xs text-gray-500 dark:text-gray-400">{agent.id}</p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={agent.status} />
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      // Toggle status
                    }}
                    className="p-1.5 hover:bg-gray-100 dark:hover:bg-gray-700 rounded"
                  >
                    {agent.status === 'active' ? (
                      <Pause className="w-4 h-4 text-gray-500" />
                    ) : (
                      <Play className="w-4 h-4 text-gray-500" />
                    )}
                  </button>
                </div>
              </div>

              <p className="text-sm text-gray-600 dark:text-gray-300 mb-4">
                {typeConfig.description}
              </p>

              <div className="grid grid-cols-4 gap-2 mb-4">
                <MetricBox label="Success" value={`${agent.successRate}%`} />
                <MetricBox label="Decisions" value={agent.totalDecisions.toString()} />
                <MetricBox
                  label="PnL"
                  value={`$${agent.pnl.toLocaleString()}`}
                  positive={agent.pnl >= 0}
                />
                <MetricBox label="Model" value={agent.model.split('-')[0]} />
              </div>

              <div className="flex items-center justify-between text-sm">
                <span className="text-gray-500 dark:text-gray-400">
                  <Clock className="w-4 h-4 inline mr-1" />
                  Last active: {agent.lastActive}
                </span>
                <button className="flex items-center text-violet-600 dark:text-violet-400 hover:underline">
                  View Details
                  <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            </div>
          );
        })}
      </div>

      {/* Agent Detail Panel */}
      {selectedAgentData && (
        <div className="card">
          <div className="flex items-center justify-between mb-6">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
              Agent Details: {selectedAgentData.id}
            </h3>
            <div className="flex items-center gap-2">
              <button className="flex items-center gap-2 px-3 py-1.5 text-sm bg-gray-100 dark:bg-gray-700 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-600">
                <Eye className="w-4 h-4" />
                View Logs
              </button>
              <button className="flex items-center gap-2 px-3 py-1.5 text-sm bg-gray-100 dark:bg-gray-700 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-600">
                <Settings className="w-4 h-4" />
                Configure
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {/* Recent Decisions */}
            <div className="md:col-span-2">
              <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-3">
                Recent Decisions
              </h4>
              <div className="space-y-2">
                {selectedAgentData.recentDecisions.map((decision, i) => (
                  <div
                    key={i}
                    className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg"
                  >
                    <div className="flex items-center gap-3">
                      <span className="text-sm text-gray-500 w-12">{decision.time}</span>
                      <DecisionBadge action={decision.action} />
                      <span className="text-sm text-gray-600 dark:text-gray-300">
                        {decision.reason}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <Brain className="w-4 h-4 text-gray-400" />
                      <span className="text-sm text-gray-500">
                        {(decision.confidence * 100).toFixed(0)}%
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Metrics */}
            <div>
              <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-3">
                Performance Metrics
              </h4>
              <div className="space-y-3">
                <div className="p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
                  <p className="text-xs text-gray-500 dark:text-gray-400">Avg Confidence</p>
                  <p className="text-lg font-semibold text-gray-900 dark:text-white">
                    {(selectedAgentData.metrics.avgConfidence * 100).toFixed(0)}%
                  </p>
                </div>
                <div className="p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
                  <p className="text-xs text-gray-500 dark:text-gray-400">Avg Response Time</p>
                  <p className="text-lg font-semibold text-gray-900 dark:text-white">
                    {selectedAgentData.metrics.avgResponseTime}
                  </p>
                </div>
                <div className="p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
                  <p className="text-xs text-gray-500 dark:text-gray-400">Vetoed Decisions</p>
                  <p className="text-lg font-semibold text-gray-900 dark:text-white">
                    {selectedAgentData.metrics.vetoedDecisions}
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function MetricBox({
  label,
  value,
  positive,
}: {
  label: string;
  value: string;
  positive?: boolean;
}) {
  return (
    <div className="p-2 bg-gray-50 dark:bg-gray-700/50 rounded text-center">
      <p className="text-xs text-gray-500 dark:text-gray-400">{label}</p>
      <p
        className={clsx(
          'font-semibold',
          positive !== undefined
            ? positive
              ? 'text-green-600'
              : 'text-red-600'
            : 'text-gray-900 dark:text-white'
        )}
      >
        {value}
      </p>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const configs: Record<string, { bg: string; text: string; dot: string }> = {
    active: {
      bg: 'bg-green-100 dark:bg-green-900/30',
      text: 'text-green-700 dark:text-green-400',
      dot: 'bg-green-500 animate-pulse',
    },
    paused: {
      bg: 'bg-yellow-100 dark:bg-yellow-900/30',
      text: 'text-yellow-700 dark:text-yellow-400',
      dot: 'bg-yellow-500',
    },
    error: {
      bg: 'bg-red-100 dark:bg-red-900/30',
      text: 'text-red-700 dark:text-red-400',
      dot: 'bg-red-500',
    },
  };

  const config = configs[status] || configs.paused;

  return (
    <span
      className={clsx(
        'flex items-center gap-1.5 px-2 py-1 rounded-full text-xs font-medium',
        config.bg,
        config.text
      )}
    >
      <span className={clsx('w-1.5 h-1.5 rounded-full', config.dot)} />
      {status}
    </span>
  );
}

function DecisionBadge({ action }: { action: string }) {
  const configs: Record<string, { bg: string; text: string; icon: React.ElementType }> = {
    EXECUTE: {
      bg: 'bg-green-100 dark:bg-green-900/30',
      text: 'text-green-700 dark:text-green-400',
      icon: CheckCircle,
    },
    HOLD: {
      bg: 'bg-gray-100 dark:bg-gray-600',
      text: 'text-gray-700 dark:text-gray-300',
      icon: Clock,
    },
    APPROVED: {
      bg: 'bg-blue-100 dark:bg-blue-900/30',
      text: 'text-blue-700 dark:text-blue-400',
      icon: CheckCircle,
    },
    VETOED: {
      bg: 'bg-red-100 dark:bg-red-900/30',
      text: 'text-red-700 dark:text-red-400',
      icon: XCircle,
    },
  };

  const config = configs[action] || configs.HOLD;
  const Icon = config.icon;

  return (
    <span
      className={clsx(
        'flex items-center gap-1 px-2 py-1 rounded text-xs font-medium',
        config.bg,
        config.text
      )}
    >
      <Icon className="w-3 h-3" />
      {action}
    </span>
  );
}
