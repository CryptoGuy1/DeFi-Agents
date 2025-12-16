import { useState } from 'react';
import {
  Shield,
  AlertTriangle,
  TrendingDown,
  Activity,
  PieChart,
  BarChart3,
  AlertCircle,
  CheckCircle,
  XCircle,
  RefreshCw,
  Settings,
  Download,
} from 'lucide-react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  AreaChart,
  Area,
  RadialBarChart,
  RadialBar,
} from 'recharts';
import { clsx } from 'clsx';

// Mock risk data
const riskMetrics = {
  overallScore: 32,
  var95: 3.2,
  var99: 5.1,
  maxDrawdown: 0.8,
  concentration: 38,
  correlation: 55,
  liquidationRisk: 2,
  healthFactor: 2.1,
};

const positions = [
  {
    protocol: 'Aave V3',
    asset: 'USDC',
    type: 'Supply',
    value: 50000,
    apy: 4.5,
    healthFactor: 2.1,
    risk: 'low',
    exposure: 44.4,
  },
  {
    protocol: 'Compound V3',
    asset: 'USDC',
    type: 'Supply',
    value: 30000,
    apy: 4.2,
    healthFactor: null,
    risk: 'low',
    exposure: 26.7,
  },
  {
    protocol: 'Curve',
    asset: '3pool LP',
    type: 'Liquidity',
    value: 15000,
    apy: 3.8,
    healthFactor: null,
    risk: 'medium',
    exposure: 13.3,
  },
  {
    protocol: 'Cash',
    asset: 'USDC',
    type: 'Reserve',
    value: 17500,
    apy: 0,
    healthFactor: null,
    risk: 'none',
    exposure: 15.6,
  },
];

const healthHistory = [
  { time: '00:00', health: 2.1, threshold: 1.5 },
  { time: '04:00', health: 2.05, threshold: 1.5 },
  { time: '08:00', health: 1.95, threshold: 1.5 },
  { time: '12:00', health: 2.0, threshold: 1.5 },
  { time: '16:00', health: 2.15, threshold: 1.5 },
  { time: '20:00', health: 2.1, threshold: 1.5 },
  { time: 'Now', health: 2.1, threshold: 1.5 },
];

const recentAlerts = [
  {
    id: 1,
    type: 'info',
    message: 'Portfolio VaR within acceptable limits',
    time: '5 min ago',
    resolved: true,
  },
  {
    id: 2,
    type: 'warning',
    message: 'Health factor dropped to 1.9 (threshold: 1.5)',
    time: '2 hours ago',
    resolved: true,
  },
  {
    id: 3,
    type: 'success',
    message: 'Collateral added, health factor restored to 2.1',
    time: '2 hours ago',
    resolved: true,
  },
];

const riskLimits = [
  { name: 'Max Single Trade', current: 8.5, limit: 10, unit: '%' },
  { name: 'Protocol Exposure', current: 44.4, limit: 25, unit: '%', exceeded: true },
  { name: 'Max Drawdown', current: 0.8, limit: 15, unit: '%' },
  { name: 'Health Factor', current: 2.1, limit: 1.5, unit: '', inverse: true },
];

export default function RiskPage() {
  const [timeRange, setTimeRange] = useState('24h');

  const getRiskColor = (score: number) => {
    if (score < 30) return 'text-green-500';
    if (score < 50) return 'text-yellow-500';
    if (score < 70) return 'text-orange-500';
    return 'text-red-500';
  };

  const getRiskLabel = (score: number) => {
    if (score < 30) return 'Low';
    if (score < 50) return 'Medium';
    if (score < 70) return 'High';
    return 'Critical';
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Risk Management</h1>
          <p className="text-gray-500 dark:text-gray-400">
            Monitor portfolio risk and position health
          </p>
        </div>
        <div className="flex items-center gap-3">
          <select
            value={timeRange}
            onChange={(e) => setTimeRange(e.target.value)}
            className="px-3 py-2 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg text-sm"
          >
            <option value="1h">Last Hour</option>
            <option value="24h">Last 24 Hours</option>
            <option value="7d">Last 7 Days</option>
            <option value="30d">Last 30 Days</option>
          </select>
          <button className="flex items-center gap-2 px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors">
            <AlertTriangle className="w-4 h-4" />
            Emergency Stop
          </button>
        </div>
      </div>

      {/* Risk Score and Key Metrics */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        {/* Overall Risk Score */}
        <div className="card lg:col-span-1">
          <h3 className="text-sm font-medium text-gray-500 dark:text-gray-400 mb-4">
            Overall Risk Score
          </h3>
          <div className="flex items-center justify-center">
            <div className="relative">
              <svg className="w-32 h-32 transform -rotate-90">
                <circle
                  cx="64"
                  cy="64"
                  r="56"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="12"
                  className="text-gray-200 dark:text-gray-700"
                />
                <circle
                  cx="64"
                  cy="64"
                  r="56"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="12"
                  strokeLinecap="round"
                  strokeDasharray={`${(riskMetrics.overallScore / 100) * 352} 352`}
                  className={getRiskColor(riskMetrics.overallScore)}
                />
              </svg>
              <div className="absolute inset-0 flex flex-col items-center justify-center">
                <span className={clsx('text-3xl font-bold', getRiskColor(riskMetrics.overallScore))}>
                  {riskMetrics.overallScore}
                </span>
                <span className="text-sm text-gray-500">{getRiskLabel(riskMetrics.overallScore)}</span>
              </div>
            </div>
          </div>
        </div>

        {/* Key Metrics */}
        <div className="lg:col-span-3 grid grid-cols-2 md:grid-cols-4 gap-4">
          <MetricCard
            title="VaR (95%)"
            value={`${riskMetrics.var95}%`}
            subtitle="Daily"
            icon={TrendingDown}
            status="normal"
          />
          <MetricCard
            title="Max Drawdown"
            value={`${riskMetrics.maxDrawdown}%`}
            subtitle="Current"
            icon={Activity}
            status="good"
          />
          <MetricCard
            title="Concentration"
            value={`${riskMetrics.concentration}%`}
            subtitle="Top position"
            icon={PieChart}
            status="warning"
          />
          <MetricCard
            title="Liquidation Risk"
            value={`${riskMetrics.liquidationRisk}%`}
            subtitle="Probability"
            icon={AlertCircle}
            status="good"
          />
        </div>
      </div>

      {/* Health Factor Chart and Limits */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Health Factor Chart */}
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
              Health Factor History
            </h3>
            <div className="flex items-center gap-2 text-sm">
              <span className="flex items-center gap-1 text-green-500">
                <div className="w-3 h-1 bg-green-500 rounded" /> Current
              </span>
              <span className="flex items-center gap-1 text-red-500">
                <div className="w-3 h-1 bg-red-500 rounded dashed" /> Threshold
              </span>
            </div>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={healthHistory}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.2} />
                <XAxis dataKey="time" stroke="#9ca3af" fontSize={12} />
                <YAxis stroke="#9ca3af" fontSize={12} domain={[1, 3]} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#1f2937',
                    border: 'none',
                    borderRadius: '8px',
                    color: '#f9fafb',
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="health"
                  stroke="#22c55e"
                  fill="#22c55e"
                  fillOpacity={0.2}
                  strokeWidth={2}
                />
                <Line
                  type="monotone"
                  dataKey="threshold"
                  stroke="#ef4444"
                  strokeDasharray="5 5"
                  dot={false}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Risk Limits */}
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
              Risk Limits
            </h3>
            <button className="text-sm text-violet-600 dark:text-violet-400 hover:underline">
              <Settings className="w-4 h-4 inline mr-1" />
              Configure
            </button>
          </div>
          <div className="space-y-4">
            {riskLimits.map((limit) => (
              <div key={limit.name}>
                <div className="flex items-center justify-between mb-1">
                  <span className="text-sm text-gray-600 dark:text-gray-300">{limit.name}</span>
                  <span
                    className={clsx(
                      'text-sm font-medium',
                      limit.exceeded
                        ? 'text-red-500'
                        : limit.inverse
                        ? limit.current > limit.limit
                          ? 'text-green-500'
                          : 'text-red-500'
                        : 'text-gray-900 dark:text-white'
                    )}
                  >
                    {limit.current}
                    {limit.unit} / {limit.limit}
                    {limit.unit}
                  </span>
                </div>
                <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                  <div
                    className={clsx(
                      'h-full rounded-full transition-all',
                      limit.exceeded
                        ? 'bg-red-500'
                        : limit.inverse
                        ? 'bg-green-500'
                        : (limit.current / limit.limit) * 100 > 80
                        ? 'bg-yellow-500'
                        : 'bg-green-500'
                    )}
                    style={{
                      width: `${Math.min((limit.current / limit.limit) * 100, 100)}%`,
                    }}
                  />
                </div>
                {limit.exceeded && (
                  <p className="text-xs text-red-500 mt-1">
                    <AlertTriangle className="w-3 h-3 inline mr-1" />
                    Limit exceeded - consider rebalancing
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Positions and Alerts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Positions Table */}
        <div className="lg:col-span-2 card">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
              Position Risk Analysis
            </h3>
            <button className="text-sm text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200">
              <Download className="w-4 h-4 inline mr-1" />
              Export
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="text-left text-sm text-gray-500 dark:text-gray-400 border-b border-gray-200 dark:border-gray-700">
                  <th className="pb-3 font-medium">Position</th>
                  <th className="pb-3 font-medium">Value</th>
                  <th className="pb-3 font-medium">APY</th>
                  <th className="pb-3 font-medium">Health</th>
                  <th className="pb-3 font-medium">Exposure</th>
                  <th className="pb-3 font-medium">Risk</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100 dark:divide-gray-700">
                {positions.map((position, i) => (
                  <tr key={i} className="text-sm">
                    <td className="py-3">
                      <div>
                        <p className="font-medium text-gray-900 dark:text-white">
                          {position.protocol}
                        </p>
                        <p className="text-gray-500 dark:text-gray-400">
                          {position.asset} • {position.type}
                        </p>
                      </div>
                    </td>
                    <td className="py-3 text-gray-900 dark:text-white">
                      ${position.value.toLocaleString()}
                    </td>
                    <td className="py-3 text-gray-900 dark:text-white">{position.apy}%</td>
                    <td className="py-3">
                      {position.healthFactor ? (
                        <span
                          className={clsx(
                            'font-medium',
                            position.healthFactor > 2
                              ? 'text-green-500'
                              : position.healthFactor > 1.5
                              ? 'text-yellow-500'
                              : 'text-red-500'
                          )}
                        >
                          {position.healthFactor}
                        </span>
                      ) : (
                        <span className="text-gray-400">N/A</span>
                      )}
                    </td>
                    <td className="py-3">
                      <div className="flex items-center gap-2">
                        <div className="w-16 h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                          <div
                            className={clsx(
                              'h-full rounded-full',
                              position.exposure > 25 ? 'bg-red-500' : 'bg-green-500'
                            )}
                            style={{ width: `${position.exposure}%` }}
                          />
                        </div>
                        <span className="text-gray-500">{position.exposure.toFixed(1)}%</span>
                      </div>
                    </td>
                    <td className="py-3">
                      <RiskBadge risk={position.risk} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Recent Alerts */}
        <div className="card">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Recent Alerts
          </h3>
          <div className="space-y-3">
            {recentAlerts.map((alert) => (
              <div
                key={alert.id}
                className={clsx(
                  'p-3 rounded-lg border-l-4',
                  alert.type === 'warning' &&
                    'bg-yellow-50 dark:bg-yellow-900/20 border-yellow-500',
                  alert.type === 'success' &&
                    'bg-green-50 dark:bg-green-900/20 border-green-500',
                  alert.type === 'info' && 'bg-blue-50 dark:bg-blue-900/20 border-blue-500',
                  alert.type === 'error' && 'bg-red-50 dark:bg-red-900/20 border-red-500'
                )}
              >
                <div className="flex items-start justify-between">
                  <div className="flex items-start gap-2">
                    {alert.type === 'warning' && (
                      <AlertTriangle className="w-4 h-4 text-yellow-500 mt-0.5" />
                    )}
                    {alert.type === 'success' && (
                      <CheckCircle className="w-4 h-4 text-green-500 mt-0.5" />
                    )}
                    {alert.type === 'info' && (
                      <AlertCircle className="w-4 h-4 text-blue-500 mt-0.5" />
                    )}
                    <div>
                      <p className="text-sm text-gray-900 dark:text-white">{alert.message}</p>
                      <p className="text-xs text-gray-500 mt-1">{alert.time}</p>
                    </div>
                  </div>
                  {alert.resolved && (
                    <CheckCircle className="w-4 h-4 text-green-500" />
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

function MetricCard({
  title,
  value,
  subtitle,
  icon: Icon,
  status,
}: {
  title: string;
  value: string;
  subtitle: string;
  icon: React.ElementType;
  status: 'good' | 'normal' | 'warning' | 'danger';
}) {
  const statusColors = {
    good: 'text-green-500',
    normal: 'text-blue-500',
    warning: 'text-yellow-500',
    danger: 'text-red-500',
  };

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-2">
        <span className="text-sm text-gray-500 dark:text-gray-400">{title}</span>
        <Icon className={clsx('w-5 h-5', statusColors[status])} />
      </div>
      <p className="text-2xl font-bold text-gray-900 dark:text-white">{value}</p>
      <p className="text-xs text-gray-500 dark:text-gray-400">{subtitle}</p>
    </div>
  );
}

function RiskBadge({ risk }: { risk: string }) {
  const configs: Record<string, { bg: string; text: string }> = {
    low: { bg: 'bg-green-100 dark:bg-green-900/30', text: 'text-green-700 dark:text-green-400' },
    medium: { bg: 'bg-yellow-100 dark:bg-yellow-900/30', text: 'text-yellow-700 dark:text-yellow-400' },
    high: { bg: 'bg-red-100 dark:bg-red-900/30', text: 'text-red-700 dark:text-red-400' },
    none: { bg: 'bg-gray-100 dark:bg-gray-700', text: 'text-gray-600 dark:text-gray-300' },
  };

  const config = configs[risk] || configs.medium;

  return (
    <span className={clsx('px-2 py-1 rounded text-xs font-medium', config.bg, config.text)}>
      {risk}
    </span>
  );
}
