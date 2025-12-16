import { useState } from 'react';
import {
  Save,
  AlertTriangle,
  Shield,
  Wallet,
  Bell,
  Sliders,
  Key,
  Globe,
  Database,
  RefreshCw,
} from 'lucide-react';
import toast from 'react-hot-toast';

export default function Settings() {
  const [settings, setSettings] = useState({
    // Risk Parameters
    maxSingleTrade: 10,
    maxProtocolExposure: 25,
    maxDrawdown: 15,
    minHealthFactor: 1.5,
    humanApprovalThreshold: 50000,
    
    // Execution
    executionInterval: 60,
    gasMultiplier: 1.1,
    maxGasPrice: 100,
    
    // Notifications
    emailNotifications: true,
    telegramNotifications: false,
    slackWebhook: '',
    
    // API Keys
    openaiKey: '••••••••••••••••',
    alchemyKey: '••••••••••••••••',
    
    // Network
    rpcUrl: 'https://eth-mainnet.g.alchemy.com/v2/...',
    chainId: 1,
  });

  const handleSave = () => {
    toast.success('Settings saved successfully');
  };

  const handleReset = () => {
    toast('Settings reset to defaults');
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Settings</h1>
          <p className="text-gray-500 dark:text-gray-400">Configure system parameters</p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={handleReset}
            className="flex items-center gap-2 px-4 py-2 bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-200 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors"
          >
            <RefreshCw className="w-4 h-4" />
            Reset
          </button>
          <button
            onClick={handleSave}
            className="flex items-center gap-2 px-4 py-2 bg-purple-500 hover:bg-purple-600 text-white rounded-lg transition-colors"
          >
            <Save className="w-4 h-4" />
            Save Changes
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Risk Parameters */}
        <div className="card">
          <div className="flex items-center gap-2 mb-6">
            <Shield className="w-5 h-5 text-purple-500" />
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
              Risk Parameters
            </h3>
          </div>
          
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                Max Single Trade (% of portfolio)
              </label>
              <div className="flex items-center gap-4">
                <input
                  type="range"
                  min="1"
                  max="50"
                  value={settings.maxSingleTrade}
                  onChange={(e) => setSettings({ ...settings, maxSingleTrade: Number(e.target.value) })}
                  className="flex-1"
                />
                <span className="w-16 text-right font-medium text-gray-900 dark:text-white">
                  {settings.maxSingleTrade}%
                </span>
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                Max Protocol Exposure (%)
              </label>
              <div className="flex items-center gap-4">
                <input
                  type="range"
                  min="10"
                  max="50"
                  value={settings.maxProtocolExposure}
                  onChange={(e) => setSettings({ ...settings, maxProtocolExposure: Number(e.target.value) })}
                  className="flex-1"
                />
                <span className="w-16 text-right font-medium text-gray-900 dark:text-white">
                  {settings.maxProtocolExposure}%
                </span>
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                Max Drawdown Tolerance (%)
              </label>
              <div className="flex items-center gap-4">
                <input
                  type="range"
                  min="5"
                  max="30"
                  value={settings.maxDrawdown}
                  onChange={(e) => setSettings({ ...settings, maxDrawdown: Number(e.target.value) })}
                  className="flex-1"
                />
                <span className="w-16 text-right font-medium text-gray-900 dark:text-white">
                  {settings.maxDrawdown}%
                </span>
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                Min Health Factor (Lending)
              </label>
              <input
                type="number"
                step="0.1"
                min="1.1"
                max="3"
                value={settings.minHealthFactor}
                onChange={(e) => setSettings({ ...settings, minHealthFactor: Number(e.target.value) })}
                className="w-full px-3 py-2 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                Human Approval Threshold ($)
              </label>
              <input
                type="number"
                min="1000"
                step="1000"
                value={settings.humanApprovalThreshold}
                onChange={(e) => setSettings({ ...settings, humanApprovalThreshold: Number(e.target.value) })}
                className="w-full px-3 py-2 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
              <p className="text-xs text-gray-500 mt-1">
                Trades above this value require manual approval
              </p>
            </div>
          </div>
        </div>

        {/* Execution Settings */}
        <div className="card">
          <div className="flex items-center gap-2 mb-6">
            <Sliders className="w-5 h-5 text-purple-500" />
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
              Execution Settings
            </h3>
          </div>
          
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                Execution Interval (seconds)
              </label>
              <select
                value={settings.executionInterval}
                onChange={(e) => setSettings({ ...settings, executionInterval: Number(e.target.value) })}
                className="w-full px-3 py-2 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500"
              >
                <option value={30}>30 seconds</option>
                <option value={60}>1 minute</option>
                <option value={300}>5 minutes</option>
                <option value={900}>15 minutes</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                Gas Price Multiplier
              </label>
              <input
                type="number"
                step="0.05"
                min="1"
                max="2"
                value={settings.gasMultiplier}
                onChange={(e) => setSettings({ ...settings, gasMultiplier: Number(e.target.value) })}
                className="w-full px-3 py-2 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                Max Gas Price (gwei)
              </label>
              <input
                type="number"
                min="10"
                max="500"
                value={settings.maxGasPrice}
                onChange={(e) => setSettings({ ...settings, maxGasPrice: Number(e.target.value) })}
                className="w-full px-3 py-2 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
              <p className="text-xs text-gray-500 mt-1">
                Transactions will be delayed if gas exceeds this limit
              </p>
            </div>
          </div>
        </div>

        {/* Notifications */}
        <div className="card">
          <div className="flex items-center gap-2 mb-6">
            <Bell className="w-5 h-5 text-purple-500" />
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
              Notifications
            </h3>
          </div>
          
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="font-medium text-gray-900 dark:text-white">Email Notifications</p>
                <p className="text-sm text-gray-500">Receive alerts via email</p>
              </div>
              <label className="relative inline-flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={settings.emailNotifications}
                  onChange={(e) => setSettings({ ...settings, emailNotifications: e.target.checked })}
                  className="sr-only peer"
                />
                <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-purple-300 dark:peer-focus:ring-purple-800 rounded-full peer dark:bg-gray-700 peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all dark:border-gray-600 peer-checked:bg-purple-600"></div>
              </label>
            </div>

            <div className="flex items-center justify-between">
              <div>
                <p className="font-medium text-gray-900 dark:text-white">Telegram Notifications</p>
                <p className="text-sm text-gray-500">Receive alerts via Telegram</p>
              </div>
              <label className="relative inline-flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={settings.telegramNotifications}
                  onChange={(e) => setSettings({ ...settings, telegramNotifications: e.target.checked })}
                  className="sr-only peer"
                />
                <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-purple-300 dark:peer-focus:ring-purple-800 rounded-full peer dark:bg-gray-700 peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all dark:border-gray-600 peer-checked:bg-purple-600"></div>
              </label>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                Slack Webhook URL
              </label>
              <input
                type="url"
                value={settings.slackWebhook}
                onChange={(e) => setSettings({ ...settings, slackWebhook: e.target.value })}
                placeholder="https://hooks.slack.com/..."
                className="w-full px-3 py-2 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
            </div>
          </div>
        </div>

        {/* API Keys */}
        <div className="card">
          <div className="flex items-center gap-2 mb-6">
            <Key className="w-5 h-5 text-purple-500" />
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
              API Keys
            </h3>
          </div>
          
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                OpenAI API Key
              </label>
              <input
                type="password"
                value={settings.openaiKey}
                onChange={(e) => setSettings({ ...settings, openaiKey: e.target.value })}
                className="w-full px-3 py-2 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                Alchemy API Key
              </label>
              <input
                type="password"
                value={settings.alchemyKey}
                onChange={(e) => setSettings({ ...settings, alchemyKey: e.target.value })}
                className="w-full px-3 py-2 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
            </div>
          </div>
        </div>

        {/* Network */}
        <div className="card lg:col-span-2">
          <div className="flex items-center gap-2 mb-6">
            <Globe className="w-5 h-5 text-purple-500" />
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
              Network Configuration
            </h3>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                RPC URL
              </label>
              <input
                type="url"
                value={settings.rpcUrl}
                onChange={(e) => setSettings({ ...settings, rpcUrl: e.target.value })}
                className="w-full px-3 py-2 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                Chain ID
              </label>
              <select
                value={settings.chainId}
                onChange={(e) => setSettings({ ...settings, chainId: Number(e.target.value) })}
                className="w-full px-3 py-2 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500"
              >
                <option value={1}>Ethereum Mainnet (1)</option>
                <option value={137}>Polygon (137)</option>
                <option value={42161}>Arbitrum (42161)</option>
                <option value={10}>Optimism (10)</option>
                <option value={31337}>Localhost (31337)</option>
              </select>
            </div>
          </div>
        </div>
      </div>

      {/* Warning */}
      <div className="p-4 rounded-lg bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800">
        <div className="flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-yellow-500 mt-0.5" />
          <div>
            <p className="font-medium text-yellow-800 dark:text-yellow-200">
              Important: Changes require restart
            </p>
            <p className="text-sm text-yellow-700 dark:text-yellow-300 mt-1">
              Modifying risk parameters or API keys will require the orchestrator to restart.
              Active positions will be monitored but no new trades will execute during restart.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
