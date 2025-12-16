import { useState } from 'react';
import {
  Play,
  Pause,
  RotateCcw,
  Download,
  Calendar,
  TrendingUp,
  TrendingDown,
  Activity,
  Settings,
  ChevronDown,
  CheckCircle,
  Clock,
} from 'lucide-react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
  Area,
  AreaChart,
} from 'recharts';

// Mock backtest results
const backtestResults = {
  status: 'completed',
  progress: 100,
  startDate: '2023-01-01',
  endDate: '2024-01-01',
  initialCapital: 100000,
  finalValue: 128500,
  totalReturn: 28.5,
  sharpeRatio: 1.92,
  sortinoRatio: 2.45,
  maxDrawdown: 8.2,
  winRate: 74,
  totalTrades: 1847,
  profitFactor: 2.8,
  avgTradeReturn: 0.42,
  bestMonth: { month: 'November 2023', return: 8.5 },
  worstMonth: { month: 'March 2023', return: -3.2 },
};

const equityCurve = [
  { date: 'Jan 23', value: 100000, benchmark: 100000 },
  { date: 'Feb 23', value: 102500, benchmark: 101000 },
  { date: 'Mar 23', value: 99200, benchmark: 98500 },
  { date: 'Apr 23', value: 104800, benchmark: 102000 },
  { date: 'May 23', value: 108200, benchmark: 103500 },
  { date: 'Jun 23', value: 106500, benchmark: 105000 },
  { date: 'Jul 23', value: 112000, benchmark: 107500 },
  { date: 'Aug 23', value: 115500, benchmark: 108000 },
  { date: 'Sep 23', value: 113800, benchmark: 106500 },
  { date: 'Oct 23', value: 118200, benchmark: 109000 },
  { date: 'Nov 23', value: 128300, benchmark: 112000 },
  { date: 'Dec 23', value: 125800, benchmark: 114500 },
  { date: 'Jan 24', value: 128500, benchmark: 115000 },
];

const monthlyReturns = [
  { month: 'Jan', return: 2.5 },
  { month: 'Feb', return: -3.2 },
  { month: 'Mar', return: 5.6 },
  { month: 'Apr', return: 3.2 },
  { month: 'May', return: -1.6 },
  { month: 'Jun', return: 5.2 },
  { month: 'Jul', return: 3.1 },
  { month: 'Aug', return: -1.5 },
  { month: 'Sep', return: 3.9 },
  { month: 'Oct', return: 8.5 },
  { month: 'Nov', return: -1.9 },
  { month: 'Dec', return: 2.1 },
];

const drawdownData = [
  { date: 'Jan', drawdown: 0 },
  { date: 'Feb', drawdown: -2.8 },
  { date: 'Mar', drawdown: -8.2 },
  { date: 'Apr', drawdown: -3.1 },
  { date: 'May', drawdown: -1.5 },
  { date: 'Jun', drawdown: -4.2 },
  { date: 'Jul', drawdown: 0 },
  { date: 'Aug', drawdown: -2.1 },
  { date: 'Sep', drawdown: -5.8 },
  { date: 'Oct', drawdown: 0 },
  { date: 'Nov', drawdown: -1.2 },
  { date: 'Dec', drawdown: -2.5 },
];

const strategies = [
  { id: 'yield', name: 'Yield Optimization', enabled: true },
  { id: 'arb', name: 'Arbitrage', enabled: true },
  { id: 'rebalance', name: 'Portfolio Rebalancing', enabled: true },
  { id: 'liquidation', name: 'Liquidation Protection', enabled: false },
];

export default function Backtesting() {
  const [isRunning, setIsRunning] = useState(false);
  const [config, setConfig] = useState({
    startDate: '2023-01-01',
    endDate: '2024-01-01',
    initialCapital: 100000,
    strategies: strategies,
  });

  const handleRunBacktest = () => {
    setIsRunning(true);
    // Simulate backtest completion
    setTimeout(() => setIsRunning(false), 3000);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Backtesting</h1>
          <p className="text-gray-500 dark:text-gray-400">Simulate strategies on historical data</p>
        </div>
        <div className="flex items-center gap-3">
          <button className="flex items-center gap-2 px-4 py-2 bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-200 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors">
            <Download className="w-4 h-4" />
            Export Report
          </button>
          <button
            onClick={handleRunBacktest}
            disabled={isRunning}
            className="flex items-center gap-2 px-4 py-2 bg-purple-500 hover:bg-purple-600 disabled:bg-purple-400 text-white rounded-lg transition-colors"
          >
            {isRunning ? (
              <>
                <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                Running...
              </>
            ) : (
              <>
                <Play className="w-4 h-4" />
                Run Backtest
              </>
            )}
          </button>
        </div>
      </div>

      {/* Configuration Panel */}
      <div className="card">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
          Backtest Configuration
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Start Date
            </label>
            <input
              type="date"
              value={config.startDate}
              onChange={(e) => setConfig({ ...config, startDate: e.target.value })}
              className="w-full px-3 py-2 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              End Date
            </label>
            <input
              type="date"
              value={config.endDate}
              onChange={(e) => setConfig({ ...config, endDate: e.target.value })}
              className="w-full px-3 py-2 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Initial Capital
            </label>
            <input
              type="number"
              value={config.initialCapital}
              onChange={(e) => setConfig({ ...config, initialCapital: Number(e.target.value) })}
              className="w-full px-3 py-2 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Strategies
            </label>
            <div className="flex flex-wrap gap-2">
              {strategies.map((s) => (
                <span
                  key={s.id}
                  className={`px-2 py-1 rounded text-xs font-medium cursor-pointer transition-colors ${
                    s.enabled
                      ? 'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-400'
                      : 'bg-gray-100 text-gray-500 dark:bg-gray-700 dark:text-gray-400'
                  }`}
                >
                  {s.name}
                </span>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Results Summary */}
      {backtestResults.status === 'completed' && (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-8 gap-4">
            <MetricCard
              title="Total Return"
              value={`${backtestResults.totalReturn}%`}
              positive={backtestResults.totalReturn > 0}
            />
            <MetricCard
              title="Final Value"
              value={`$${backtestResults.finalValue.toLocaleString()}`}
              positive
            />
            <MetricCard
              title="Sharpe Ratio"
              value={backtestResults.sharpeRatio.toFixed(2)}
              positive={backtestResults.sharpeRatio > 1}
            />
            <MetricCard
              title="Max Drawdown"
              value={`${backtestResults.maxDrawdown}%`}
              positive={backtestResults.maxDrawdown < 10}
            />
            <MetricCard
              title="Win Rate"
              value={`${backtestResults.winRate}%`}
              positive={backtestResults.winRate > 50}
            />
            <MetricCard
              title="Total Trades"
              value={backtestResults.totalTrades.toLocaleString()}
              positive
            />
            <MetricCard
              title="Profit Factor"
              value={backtestResults.profitFactor.toFixed(2)}
              positive={backtestResults.profitFactor > 1}
            />
            <MetricCard
              title="Avg Trade"
              value={`${backtestResults.avgTradeReturn}%`}
              positive={backtestResults.avgTradeReturn > 0}
            />
          </div>

          {/* Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Equity Curve */}
            <div className="card lg:col-span-2">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                Equity Curve vs Benchmark
              </h3>
              <div className="h-80">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={equityCurve}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.2} />
                    <XAxis dataKey="date" stroke="#9ca3af" fontSize={12} />
                    <YAxis
                      stroke="#9ca3af"
                      fontSize={12}
                      tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`}
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#1f2937',
                        border: 'none',
                        borderRadius: '8px',
                        color: '#f9fafb',
                      }}
                      formatter={(value: number) => [`$${value.toLocaleString()}`, '']}
                    />
                    <Line
                      type="monotone"
                      dataKey="value"
                      stroke="#8b5cf6"
                      strokeWidth={2}
                      dot={false}
                      name="Strategy"
                    />
                    <Line
                      type="monotone"
                      dataKey="benchmark"
                      stroke="#6b7280"
                      strokeWidth={2}
                      strokeDasharray="5 5"
                      dot={false}
                      name="Benchmark"
                    />
                    <ReferenceLine y={100000} stroke="#4b5563" strokeDasharray="3 3" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Monthly Returns */}
            <div className="card">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                Monthly Returns
              </h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={monthlyReturns}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.2} />
                    <XAxis dataKey="month" stroke="#9ca3af" fontSize={12} />
                    <YAxis stroke="#9ca3af" fontSize={12} tickFormatter={(v) => `${v}%`} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#1f2937',
                        border: 'none',
                        borderRadius: '8px',
                        color: '#f9fafb',
                      }}
                      formatter={(value: number) => [`${value}%`, 'Return']}
                    />
                    <ReferenceLine y={0} stroke="#4b5563" />
                    <Line
                      type="monotone"
                      dataKey="return"
                      stroke="#22c55e"
                      strokeWidth={2}
                      dot={{ fill: '#22c55e', r: 4 }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Drawdown */}
            <div className="card">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                Drawdown Analysis
              </h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={drawdownData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.2} />
                    <XAxis dataKey="date" stroke="#9ca3af" fontSize={12} />
                    <YAxis stroke="#9ca3af" fontSize={12} tickFormatter={(v) => `${v}%`} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#1f2937',
                        border: 'none',
                        borderRadius: '8px',
                        color: '#f9fafb',
                      }}
                      formatter={(value: number) => [`${value}%`, 'Drawdown']}
                    />
                    <ReferenceLine y={0} stroke="#4b5563" />
                    <Area
                      type="monotone"
                      dataKey="drawdown"
                      stroke="#ef4444"
                      fill="#ef4444"
                      fillOpacity={0.2}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Best/Worst Periods */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="card">
              <div className="flex items-center gap-2 mb-4">
                <TrendingUp className="w-5 h-5 text-green-500" />
                <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
                  Best Performing Months
                </h3>
              </div>
              <div className="space-y-3">
                {[
                  { month: 'November 2023', return: 8.5 },
                  { month: 'April 2023', return: 5.6 },
                  { month: 'June 2023', return: 5.2 },
                ].map((item, i) => (
                  <div
                    key={i}
                    className="flex items-center justify-between p-3 rounded-lg bg-green-50 dark:bg-green-900/20"
                  >
                    <span className="text-gray-900 dark:text-white">{item.month}</span>
                    <span className="font-semibold text-green-600">+{item.return}%</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="card">
              <div className="flex items-center gap-2 mb-4">
                <TrendingDown className="w-5 h-5 text-red-500" />
                <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
                  Worst Performing Months
                </h3>
              </div>
              <div className="space-y-3">
                {[
                  { month: 'March 2023', return: -3.2 },
                  { month: 'November 2023', return: -1.9 },
                  { month: 'May 2023', return: -1.6 },
                ].map((item, i) => (
                  <div
                    key={i}
                    className="flex items-center justify-between p-3 rounded-lg bg-red-50 dark:bg-red-900/20"
                  >
                    <span className="text-gray-900 dark:text-white">{item.month}</span>
                    <span className="font-semibold text-red-600">{item.return}%</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}

function MetricCard({
  title,
  value,
  positive,
}: {
  title: string;
  value: string;
  positive: boolean;
}) {
  return (
    <div className="card p-4">
      <p className="text-xs text-gray-500 dark:text-gray-400 mb-1">{title}</p>
      <p className={`text-lg font-bold ${positive ? 'text-green-500' : 'text-red-500'}`}>
        {value}
      </p>
    </div>
  );
}
