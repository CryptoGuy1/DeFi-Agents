import { useState, useEffect } from 'react';
import {
  Bot,
  Brain,
  Shield,
  Zap,
  TrendingUp,
  AlertTriangle,
  Play,
  Pause,
  CheckCircle,
  XCircle,
  Clock,
  Activity,
  DollarSign,
  BarChart3,
} from 'lucide-react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from 'recharts';

// Mock data - would come from API
const agents = [
  {
    id: 'yield_optimizer_001',
    name: 'Yield Optimizer',
    type: 'yield_optimizer',
    status: 'analyzing',
    icon: TrendingUp,
    color: 'text-green-500',
    bgColor: 'bg-green-100 dark:bg-green-900/30',
    successRate: 89,
    totalDecisions: 145,
    lastAction: 'Analyzing Aave vs Compound yields',
    pnl: 5250,
  },
  {
    id: 'arbitrage_hunter_001',
    name: 'Arbitrage Hunter',
    type: 'arbitrage_hunter',
    status: 'idle',
    icon: Zap,
    color: 'text-yellow-500',
    bgColor: 'bg-yellow-100 dark:bg-yellow-900/30',
    successRate: 76,
    totalDecisions: 523,
    lastAction: 'No profitable opportunities detected',
    pnl: 3120,
  },
  {
    id: 'risk_manager_001',
    name: 'Risk Manager',
    type: 'risk_manager',
    status: 'monitoring',
    icon: Shield,
    color: 'text-blue-500',
    bgColor: 'bg-blue-100 dark:bg-blue-900/30',
    successRate: 95,
    totalDecisions: 668,
    lastAction: 'All positions within risk limits',
    pnl: 0,
  },
];

const pendingApprovals = [
  {
    id: 1,
    agent: 'Yield Optimizer',
    action: 'Reallocate $75,000 from Compound to Aave',
    reasoning: 'Aave offering 4.5% APY vs Compound 4.2%. Net benefit: $225/year after gas.',
    confidence: 0.85,
    riskScore: 25,
    amount: 75000,
    timestamp: '2 minutes ago',
  },
];

const performanceData = [
  { date: '1/1', value: 100000, pnl: 0 },
  { date: '1/8', value: 101500, pnl: 1500 },
  { date: '1/15', value: 103200, pnl: 3200 },
  { date: '1/22', value: 102800, pnl: 2800 },
  { date: '1/29', value: 105100, pnl: 5100 },
  { date: '2/5', value: 108500, pnl: 8500 },
  { date: '2/12', value: 112500, pnl: 12500 },
];

const allocationData = [
  { name: 'Aave USDC', value: 50000, color: '#8b5cf6' },
  { name: 'Compound USDC', value: 30000, color: '#06b6d4' },
  { name: 'Curve 3pool', value: 15000, color: '#f59e0b' },
  { name: 'Cash', value: 17500, color: '#6b7280' },
];

const recentDecisions = [
  { time: '10:30', agent: 'Yield Optimizer', action: 'HOLD', reason: 'Gas costs exceed benefit' },
  { time: '10:15', agent: 'Risk Manager', action: 'APPROVED', reason: 'Within risk limits' },
  { time: '10:00', agent: 'Arbitrage Hunter', action: 'HOLD', reason: 'Spread too small (0.05%)' },
  { time: '09:45', agent: 'Yield Optimizer', action: 'EXECUTE', reason: 'Rebalanced to higher APY' },
];

export default function Dashboard() {
  const [orchestratorStatus, setOrchestratorStatus] = useState('running');
  
  const handleStartStop = () => {
    setOrchestratorStatus(orchestratorStatus === 'running' ? 'paused' : 'running');
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Agent Dashboard</h1>
          <p className="text-gray-500 dark:text-gray-400">Multi-Agent DeFi Strategy Framework</p>
        </div>
        <div className="flex items-center gap-3">
          <div className={`flex items-center gap-2 px-3 py-1.5 rounded-full ${
            orchestratorStatus === 'running' 
              ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400'
              : 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400'
          }`}>
            <div className={`w-2 h-2 rounded-full ${
              orchestratorStatus === 'running' ? 'bg-green-500 animate-pulse' : 'bg-yellow-500'
            }`} />
            <span className="text-sm font-medium capitalize">{orchestratorStatus}</span>
          </div>
          <button
            onClick={handleStartStop}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-colors ${
              orchestratorStatus === 'running'
                ? 'bg-yellow-500 hover:bg-yellow-600 text-white'
                : 'bg-green-500 hover:bg-green-600 text-white'
            }`}
          >
            {orchestratorStatus === 'running' ? (
              <>
                <Pause className="w-4 h-4" />
                Pause
              </>
            ) : (
              <>
                <Play className="w-4 h-4" />
                Start
              </>
            )}
          </button>
        </div>
      </div>

      {/* Stats Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <StatCard
          title="Portfolio Value"
          value="$112,500"
          change="+12.5%"
          positive
          icon={DollarSign}
        />
        <StatCard
          title="Total PnL"
          value="$12,500"
          change="+$2,400 this week"
          positive
          icon={TrendingUp}
        />
        <StatCard
          title="Active Agents"
          value="3"
          change="All operational"
          positive
          icon={Bot}
        />
        <StatCard
          title="Risk Score"
          value="32/100"
          change="Low risk"
          positive
          icon={Shield}
        />
      </div>

      {/* Agents Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {agents.map((agent) => (
          <AgentCard key={agent.id} agent={agent} />
        ))}
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Performance Chart */}
        <div className="card">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Portfolio Performance
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={performanceData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.2} />
                <XAxis dataKey="date" stroke="#9ca3af" fontSize={12} />
                <YAxis stroke="#9ca3af" fontSize={12} tickFormatter={(v) => `$${v/1000}k`} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#1f2937',
                    border: 'none',
                    borderRadius: '8px',
                    color: '#f9fafb',
                  }}
                  formatter={(value: number) => [`$${value.toLocaleString()}`, 'Value']}
                />
                <Line
                  type="monotone"
                  dataKey="value"
                  stroke="#22c55e"
                  strokeWidth={2}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Allocation Chart */}
        <div className="card">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Current Allocation
          </h3>
          <div className="h-64 flex items-center">
            <ResponsiveContainer width="60%" height="100%">
              <PieChart>
                <Pie
                  data={allocationData}
                  cx="50%"
                  cy="50%"
                  innerRadius={50}
                  outerRadius={80}
                  dataKey="value"
                >
                  {allocationData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip
                  formatter={(value: number) => [`$${value.toLocaleString()}`, '']}
                />
              </PieChart>
            </ResponsiveContainer>
            <div className="flex-1 space-y-2">
              {allocationData.map((item) => (
                <div key={item.name} className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <div
                      className="w-3 h-3 rounded-full"
                      style={{ backgroundColor: item.color }}
                    />
                    <span className="text-sm text-gray-600 dark:text-gray-400">{item.name}</span>
                  </div>
                  <span className="text-sm font-medium text-gray-900 dark:text-white">
                    ${item.value.toLocaleString()}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Pending Approvals */}
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
              Pending Approvals
            </h3>
            {pendingApprovals.length > 0 && (
              <span className="px-2 py-1 text-xs font-medium bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400 rounded-full">
                {pendingApprovals.length} pending
              </span>
            )}
          </div>
          
          {pendingApprovals.length === 0 ? (
            <p className="text-gray-500 dark:text-gray-400 text-center py-8">
              No pending approvals
            </p>
          ) : (
            <div className="space-y-4">
              {pendingApprovals.map((approval) => (
                <div
                  key={approval.id}
                  className="p-4 rounded-lg bg-gray-50 dark:bg-gray-700/50 border border-gray-200 dark:border-gray-600"
                >
                  <div className="flex items-start justify-between mb-2">
                    <div>
                      <p className="font-medium text-gray-900 dark:text-white">
                        {approval.action}
                      </p>
                      <p className="text-sm text-gray-500 dark:text-gray-400">
                        {approval.agent} • {approval.timestamp}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className={`px-2 py-1 text-xs rounded-full ${
                        approval.riskScore < 40
                          ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400'
                          : approval.riskScore < 70
                          ? 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400'
                          : 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400'
                      }`}>
                        Risk: {approval.riskScore}
                      </span>
                    </div>
                  </div>
                  
                  <div className="p-3 rounded bg-blue-50 dark:bg-blue-900/20 mb-3">
                    <p className="text-sm text-blue-800 dark:text-blue-300">
                      <Brain className="w-4 h-4 inline mr-1" />
                      <strong>Reasoning:</strong> {approval.reasoning}
                    </p>
                  </div>
                  
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-4 text-sm text-gray-500">
                      <span>Confidence: {(approval.confidence * 100).toFixed(0)}%</span>
                      <span>Amount: ${approval.amount.toLocaleString()}</span>
                    </div>
                    <div className="flex gap-2">
                      <button className="flex items-center gap-1 px-3 py-1.5 bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400 rounded-lg hover:bg-red-200 dark:hover:bg-red-900/50 transition-colors">
                        <XCircle className="w-4 h-4" />
                        Reject
                      </button>
                      <button className="flex items-center gap-1 px-3 py-1.5 bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400 rounded-lg hover:bg-green-200 dark:hover:bg-green-900/50 transition-colors">
                        <CheckCircle className="w-4 h-4" />
                        Approve
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Recent Decisions */}
        <div className="card">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Recent Agent Decisions
          </h3>
          <div className="space-y-3">
            {recentDecisions.map((decision, i) => (
              <div
                key={i}
                className="flex items-center justify-between py-2 border-b border-gray-100 dark:border-gray-700 last:border-0"
              >
                <div className="flex items-center gap-3">
                  <span className="text-sm text-gray-400 w-12">{decision.time}</span>
                  <span className="text-sm font-medium text-gray-900 dark:text-white">
                    {decision.agent}
                  </span>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-sm text-gray-500 dark:text-gray-400 max-w-[200px] truncate">
                    {decision.reason}
                  </span>
                  <span className={`px-2 py-1 text-xs font-medium rounded-full ${
                    decision.action === 'EXECUTE'
                      ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400'
                      : decision.action === 'HOLD'
                      ? 'bg-gray-100 text-gray-700 dark:bg-gray-700 dark:text-gray-300'
                      : 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400'
                  }`}>
                    {decision.action}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

// Agent Card Component
function AgentCard({ agent }: { agent: typeof agents[0] }) {
  const Icon = agent.icon;
  
  return (
    <div className="card hover:shadow-lg transition-shadow">
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-3">
          <div className={`p-2 rounded-lg ${agent.bgColor}`}>
            <Icon className={`w-5 h-5 ${agent.color}`} />
          </div>
          <div>
            <h3 className="font-semibold text-gray-900 dark:text-white">{agent.name}</h3>
            <p className="text-xs text-gray-500 dark:text-gray-400">{agent.id}</p>
          </div>
        </div>
        <StatusBadge status={agent.status} />
      </div>
      
      <p className="text-sm text-gray-600 dark:text-gray-300 mb-4 min-h-[40px]">
        {agent.lastAction}
      </p>
      
      <div className="grid grid-cols-3 gap-2 text-center">
        <div className="p-2 rounded bg-gray-50 dark:bg-gray-700/50">
          <p className="text-xs text-gray-500 dark:text-gray-400">Success</p>
          <p className="font-semibold text-gray-900 dark:text-white">{agent.successRate}%</p>
        </div>
        <div className="p-2 rounded bg-gray-50 dark:bg-gray-700/50">
          <p className="text-xs text-gray-500 dark:text-gray-400">Decisions</p>
          <p className="font-semibold text-gray-900 dark:text-white">{agent.totalDecisions}</p>
        </div>
        <div className="p-2 rounded bg-gray-50 dark:bg-gray-700/50">
          <p className="text-xs text-gray-500 dark:text-gray-400">PnL</p>
          <p className={`font-semibold ${agent.pnl >= 0 ? 'text-green-600' : 'text-red-600'}`}>
            ${agent.pnl.toLocaleString()}
          </p>
        </div>
      </div>
    </div>
  );
}

// Stat Card Component
function StatCard({
  title,
  value,
  change,
  positive,
  icon: Icon,
}: {
  title: string;
  value: string;
  change: string;
  positive: boolean;
  icon: React.ElementType;
}) {
  return (
    <div className="card">
      <div className="flex items-center justify-between mb-2">
        <span className="text-sm text-gray-500 dark:text-gray-400">{title}</span>
        <Icon className="w-5 h-5 text-gray-400" />
      </div>
      <p className="text-2xl font-bold text-gray-900 dark:text-white">{value}</p>
      <p className={`text-sm ${positive ? 'text-green-500' : 'text-red-500'}`}>
        {change}
      </p>
    </div>
  );
}

// Status Badge Component
function StatusBadge({ status }: { status: string }) {
  const configs: Record<string, { bg: string; text: string; dot: string }> = {
    idle: {
      bg: 'bg-gray-100 dark:bg-gray-700',
      text: 'text-gray-600 dark:text-gray-300',
      dot: 'bg-gray-400',
    },
    analyzing: {
      bg: 'bg-blue-100 dark:bg-blue-900/30',
      text: 'text-blue-600 dark:text-blue-400',
      dot: 'bg-blue-500 animate-pulse',
    },
    executing: {
      bg: 'bg-green-100 dark:bg-green-900/30',
      text: 'text-green-600 dark:text-green-400',
      dot: 'bg-green-500 animate-pulse',
    },
    monitoring: {
      bg: 'bg-purple-100 dark:bg-purple-900/30',
      text: 'text-purple-600 dark:text-purple-400',
      dot: 'bg-purple-500 animate-pulse',
    },
    paused: {
      bg: 'bg-yellow-100 dark:bg-yellow-900/30',
      text: 'text-yellow-600 dark:text-yellow-400',
      dot: 'bg-yellow-500',
    },
    error: {
      bg: 'bg-red-100 dark:bg-red-900/30',
      text: 'text-red-600 dark:text-red-400',
      dot: 'bg-red-500',
    },
  };
  
  const config = configs[status] || configs.idle;
  
  return (
    <span className={`flex items-center gap-1.5 px-2 py-1 rounded-full text-xs font-medium ${config.bg} ${config.text}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${config.dot}`} />
      {status}
    </span>
  );
}
