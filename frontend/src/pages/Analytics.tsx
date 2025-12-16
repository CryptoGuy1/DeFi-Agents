import { useState } from 'react';
import {
  BarChart3,
  TrendingUp,
  TrendingDown,
  Activity,
  Clock,
  Target,
  Brain,
  Zap,
  Filter,
  Download,
  Calendar,
} from 'lucide-react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  Legend,
  ComposedChart,
  Area,
} from 'recharts';

// Mock data
const performanceMetrics = {
  totalReturn: 12.5,
  totalReturnUsd: 12500,
  sharpeRatio: 1.8,
  sortinoRatio: 2.3,
  maxDrawdown: 3.2,
  winRate: 72,
  avgTradeProfit: 10.04,
  totalTrades: 1245,
  profitFactor: 2.4,
  avgHoldingTime: '4.2h',
};

const dailyReturns = [
  { date: '1/1', return: 0.8, cumulative: 0.8 },
  { date: '1/2', return: -0.3, cumulative: 0.5 },
  { date: '1/3', return: 0.5, cumulative: 1.0 },
  { date: '1/4', return: 1.2, cumulative: 2.2 },
  { date: '1/5', return: -0.1, cumulative: 2.1 },
  { date: '1/6', return: 0.6, cumulative: 2.7 },
  { date: '1/7', return: 0.9, cumulative: 3.6 },
  { date: '1/8', return: -0.4, cumulative: 3.2 },
  { date: '1/9', return: 0.7, cumulative: 3.9 },
  { date: '1/10', return: 1.1, cumulative: 5.0 },
  { date: '1/11', return: 0.4, cumulative: 5.4 },
  { date: '1/12', return: -0.2, cumulative: 5.2 },
  { date: '1/13', return: 0.8, cumulative: 6.0 },
  { date: '1/14', return: 1.5, cumulative: 7.5 },
];

const agentPerformance = [
  { name: 'Yield Optimizer', pnl: 5250, trades: 145, winRate: 89, color: '#22c55e' },
  { name: 'Arbitrage Hunter', pnl: 3120, trades: 523, winRate: 76, color: '#eab308' },
  { name: 'Liquidation Protector', pnl: 850, trades: 12, winRate: 100, color: '#3b82f6' },
  { name: 'Rebalancer', pnl: 2100, trades: 45, winRate: 82, color: '#8b5cf6' },
  { name: 'Gas Optimizer', pnl: 1180, trades: 520, winRate: 95, color: '#ec4899' },
];

const tradeDistribution = [
  { range: '<$10', count: 450 },
  { range: '$10-50', count: 380 },
  { range: '$50-100', count: 220 },
  { range: '$100-500', count: 150 },
  { range: '$500-1k', count: 35 },
  { range: '>$1k', count: 10 },
];

const hourlyActivity = [
  { hour: '0', trades: 12, volume: 5000 },
  { hour: '2', trades: 8, volume: 3000 },
  { hour: '4', trades: 15, volume: 7000 },
  { hour: '6', trades: 25, volume: 12000 },
  { hour: '8', trades: 45, volume: 25000 },
  { hour: '10', trades: 68, volume: 35000 },
  { hour: '12', trades: 82, volume: 42000 },
  { hour: '14', trades: 75, volume: 38000 },
  { hour: '16', trades: 90, volume: 48000 },
  { hour: '18', trades: 65, volume: 32000 },
  { hour: '20', trades: 40, volume: 18000 },
  { hour: '22', trades: 20, volume: 9000 },
];

const decisionBreakdown = [
  { name: 'Execute', value: 312, color: '#22c55e' },
  { name: 'Hold', value: 856, color: '#6b7280' },
  { name: 'Queue Approval', value: 45, color: '#f59e0b' },
  { name: 'Alert', value: 32, color: '#ef4444' },
];

const recentTrades = [
  { time: '10:32', agent: 'Yield Optimizer', action: 'Deposit USDC to Aave', amount: 15000, pnl: 12.50, status: 'success' },
  { time: '10:15', agent: 'Arbitrage Hunter', action: 'ETH/USDC arb Uni→Curve', amount: 5000, pnl: 8.25, status: 'success' },
  { time: '09:58', agent: 'Gas Optimizer', action: 'Batch 3 pending txs', amount: 0, pnl: 15.00, status: 'success' },
  { time: '09:45', agent: 'Rebalancer', action: 'Reduce Compound exposure', amount: 8000, pnl: -2.50, status: 'success' },
  { time: '09:30', agent: 'Arbitrage Hunter', action: 'ETH/DAI arb attempt', amount: 3000, pnl: -5.00, status: 'failed' },
];

export default function Analytics() {
  const [timeRange, setTimeRange] = useState('7d');
  const [selectedAgent, setSelectedAgent] = useState('all');

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Analytics</h1>
          <p className="text-gray-500 dark:text-gray-400">Performance metrics and insights</p>
        </div>
        <div className="flex items-center gap-3">
          <select
            value={timeRange}
            onChange={(e) => setTimeRange(e.target.value)}
            className="px-3 py-2 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-purple-500"
          >
            <option value="24h">Last 24 hours</option>
            <option value="7d">Last 7 days</option>
            <option value="30d">Last 30 days</option>
            <option value="90d">Last 90 days</option>
          </select>
          <button className="flex items-center gap-2 px-4 py-2 bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-200 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors">
            <Download className="w-4 h-4" />
            Export
          </button>
        </div>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        <MetricCard
          title="Total Return"
          value={`${performanceMetrics.totalReturn}%`}
          subvalue={`$${performanceMetrics.totalReturnUsd.toLocaleString()}`}
          positive
        />
        <MetricCard
          title="Sharpe Ratio"
          value={performanceMetrics.sharpeRatio.toFixed(2)}
          subvalue="Risk-adjusted"
          positive
        />
        <MetricCard
          title="Win Rate"
          value={`${performanceMetrics.winRate}%`}
          subvalue={`${performanceMetrics.totalTrades} trades`}
          positive
        />
        <MetricCard
          title="Max Drawdown"
          value={`${performanceMetrics.maxDrawdown}%`}
          subvalue="Peak to trough"
          positive={performanceMetrics.maxDrawdown < 5}
        />
        <MetricCard
          title="Profit Factor"
          value={performanceMetrics.profitFactor.toFixed(2)}
          subvalue="Gross P/L ratio"
          positive
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Returns Chart */}
        <div className="card">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Daily Returns
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={dailyReturns}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.2} />
                <XAxis dataKey="date" stroke="#9ca3af" fontSize={12} />
                <YAxis yAxisId="left" stroke="#9ca3af" fontSize={12} tickFormatter={(v) => `${v}%`} />
                <YAxis yAxisId="right" orientation="right" stroke="#9ca3af" fontSize={12} tickFormatter={(v) => `${v}%`} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#1f2937',
                    border: 'none',
                    borderRadius: '8px',
                    color: '#f9fafb',
                  }}
                />
                <Bar yAxisId="left" dataKey="return" fill="#8b5cf6" name="Daily Return" />
                <Line
                  yAxisId="right"
                  type="monotone"
                  dataKey="cumulative"
                  stroke="#22c55e"
                  strokeWidth={2}
                  dot={false}
                  name="Cumulative"
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Agent Performance */}
        <div className="card">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Agent Performance
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={agentPerformance} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.2} />
                <XAxis type="number" stroke="#9ca3af" fontSize={12} tickFormatter={(v) => `$${v}`} />
                <YAxis type="category" dataKey="name" stroke="#9ca3af" fontSize={11} width={100} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#1f2937',
                    border: 'none',
                    borderRadius: '8px',
                    color: '#f9fafb',
                  }}
                  formatter={(value: number) => [`$${value.toLocaleString()}`, 'PnL']}
                />
                <Bar dataKey="pnl" radius={[0, 4, 4, 0]}>
                  {agentPerformance.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Second Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Trade Distribution */}
        <div className="card">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Trade Size Distribution
          </h3>
          <div className="h-48">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={tradeDistribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.2} />
                <XAxis dataKey="range" stroke="#9ca3af" fontSize={10} />
                <YAxis stroke="#9ca3af" fontSize={12} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#1f2937',
                    border: 'none',
                    borderRadius: '8px',
                    color: '#f9fafb',
                  }}
                />
                <Bar dataKey="count" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Decision Breakdown */}
        <div className="card">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Decision Breakdown
          </h3>
          <div className="h-48 flex items-center">
            <ResponsiveContainer width="60%" height="100%">
              <PieChart>
                <Pie
                  data={decisionBreakdown}
                  cx="50%"
                  cy="50%"
                  innerRadius={40}
                  outerRadius={70}
                  dataKey="value"
                >
                  {decisionBreakdown.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#1f2937',
                    border: 'none',
                    borderRadius: '8px',
                    color: '#f9fafb',
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
            <div className="flex-1 space-y-2">
              {decisionBreakdown.map((item) => (
                <div key={item.name} className="flex items-center justify-between text-sm">
                  <div className="flex items-center gap-2">
                    <div className="w-3 h-3 rounded-full" style={{ backgroundColor: item.color }} />
                    <span className="text-gray-600 dark:text-gray-400">{item.name}</span>
                  </div>
                  <span className="font-medium text-gray-900 dark:text-white">{item.value}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Hourly Activity */}
        <div className="card">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Hourly Activity
          </h3>
          <div className="h-48">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={hourlyActivity}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.2} />
                <XAxis dataKey="hour" stroke="#9ca3af" fontSize={10} tickFormatter={(v) => `${v}:00`} />
                <YAxis stroke="#9ca3af" fontSize={12} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#1f2937',
                    border: 'none',
                    borderRadius: '8px',
                    color: '#f9fafb',
                  }}
                />
                <Line
                  type="monotone"
                  dataKey="trades"
                  stroke="#8b5cf6"
                  strokeWidth={2}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Recent Trades Table */}
      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
            Recent Trades
          </h3>
          <select
            value={selectedAgent}
            onChange={(e) => setSelectedAgent(e.target.value)}
            className="px-3 py-1.5 bg-gray-100 dark:bg-gray-700 border-0 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-purple-500"
          >
            <option value="all">All Agents</option>
            <option value="yield">Yield Optimizer</option>
            <option value="arb">Arbitrage Hunter</option>
            <option value="risk">Risk Manager</option>
          </select>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-200 dark:border-gray-700">
                <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">Time</th>
                <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">Agent</th>
                <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">Action</th>
                <th className="text-right py-3 px-4 text-sm font-medium text-gray-500">Amount</th>
                <th className="text-right py-3 px-4 text-sm font-medium text-gray-500">PnL</th>
                <th className="text-center py-3 px-4 text-sm font-medium text-gray-500">Status</th>
              </tr>
            </thead>
            <tbody>
              {recentTrades.map((trade, i) => (
                <tr
                  key={i}
                  className="border-b border-gray-100 dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800/50"
                >
                  <td className="py-3 px-4 text-sm text-gray-500">{trade.time}</td>
                  <td className="py-3 px-4">
                    <span className="text-sm font-medium text-gray-900 dark:text-white">
                      {trade.agent}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-sm text-gray-600 dark:text-gray-300">
                    {trade.action}
                  </td>
                  <td className="py-3 px-4 text-right text-sm text-gray-900 dark:text-white">
                    {trade.amount > 0 ? `$${trade.amount.toLocaleString()}` : '-'}
                  </td>
                  <td className={`py-3 px-4 text-right text-sm font-medium ${
                    trade.pnl >= 0 ? 'text-green-500' : 'text-red-500'
                  }`}>
                    {trade.pnl >= 0 ? '+' : ''}{trade.pnl.toFixed(2)}
                  </td>
                  <td className="py-3 px-4 text-center">
                    <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                      trade.status === 'success'
                        ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400'
                        : 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400'
                    }`}>
                      {trade.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

function MetricCard({
  title,
  value,
  subvalue,
  positive,
}: {
  title: string;
  value: string;
  subvalue: string;
  positive: boolean;
}) {
  return (
    <div className="card">
      <p className="text-sm text-gray-500 dark:text-gray-400 mb-1">{title}</p>
      <p className={`text-2xl font-bold ${positive ? 'text-green-500' : 'text-red-500'}`}>
        {value}
      </p>
      <p className="text-sm text-gray-500 dark:text-gray-400">{subvalue}</p>
    </div>
  );
}
