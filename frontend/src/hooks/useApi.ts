import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Types
export interface OrchestratorStatus {
  status: 'idle' | 'running' | 'paused' | 'error';
  cycle_count: number;
  agents_active: number;
  pending_approvals: number;
  last_cycle_time?: string;
}

export interface AgentInfo {
  id: string;
  type: string;
  name: string;
  status: 'idle' | 'analyzing' | 'executing' | 'waiting_approval' | 'error' | 'paused';
  total_decisions: number;
  success_rate: number;
  total_pnl: number;
  last_active: string;
  risk_score: number;
}

export interface PendingApproval {
  index: number;
  agent_id: string;
  agent_type: string;
  action: string;
  target_protocol: string;
  amount: number;
  reasoning: string;
  confidence: number;
  risk_score: number;
  timestamp: string;
}

export interface RiskMetrics {
  var_95: number;
  var_99: number;
  max_drawdown: number;
  concentration_risk: number;
  correlation_risk: number;
  liquidation_risk: number;
  overall_score: number;
}

export interface PortfolioPosition {
  protocol: string;
  asset: string;
  value_usd: number;
  apy: number;
  health_factor?: number;
  exposure_percent: number;
}

export interface PerformanceMetrics {
  total_return: number;
  sharpe_ratio: number;
  max_drawdown: number;
  win_rate: number;
  total_trades: number;
  avg_trade_profit: number;
}

export interface AgentDecision {
  id: string;
  agent_id: string;
  decision_type: string;
  action: string;
  reasoning: string;
  confidence: number;
  risk_score: number;
  timestamp: string;
}

// API functions
async function fetchApi<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${endpoint}`, {
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
    ...options,
  });
  
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(error.detail || 'API request failed');
  }
  
  return response.json();
}

// Orchestrator hooks
export function useOrchestratorStatus() {
  return useQuery<OrchestratorStatus>({
    queryKey: ['orchestrator', 'status'],
    queryFn: () => fetchApi('/api/orchestrator/status'),
    refetchInterval: 5000,
  });
}

export function useStartOrchestrator() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: () => fetchApi('/api/orchestrator/start', { method: 'POST' }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['orchestrator'] });
    },
  });
}

export function useStopOrchestrator() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: () => fetchApi('/api/orchestrator/stop', { method: 'POST' }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['orchestrator'] });
    },
  });
}

export function usePauseOrchestrator() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: () => fetchApi('/api/orchestrator/pause', { method: 'POST' }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['orchestrator'] });
    },
  });
}

// Agent hooks
export function useAgents() {
  return useQuery<AgentInfo[]>({
    queryKey: ['agents'],
    queryFn: () => fetchApi('/api/agents'),
    refetchInterval: 10000,
  });
}

export function useAgent(agentId: string) {
  return useQuery<AgentInfo>({
    queryKey: ['agents', agentId],
    queryFn: () => fetchApi(`/api/agents/${agentId}`),
    enabled: !!agentId,
  });
}

export function useAgentDecisions(agentId: string, limit: number = 10) {
  return useQuery<AgentDecision[]>({
    queryKey: ['agents', agentId, 'decisions', limit],
    queryFn: () => fetchApi(`/api/agents/${agentId}/decisions?limit=${limit}`),
    enabled: !!agentId,
  });
}

export function usePauseAgent() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (agentId: string) => fetchApi(`/api/agents/${agentId}/pause`, { method: 'POST' }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agents'] });
    },
  });
}

export function useResumeAgent() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (agentId: string) => fetchApi(`/api/agents/${agentId}/resume`, { method: 'POST' }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agents'] });
    },
  });
}

// Approval hooks
export function usePendingApprovals() {
  return useQuery<PendingApproval[]>({
    queryKey: ['approvals'],
    queryFn: () => fetchApi('/api/approvals'),
    refetchInterval: 5000,
  });
}

export function useApproveAction() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (index: number) => fetchApi(`/api/approvals/${index}/approve`, { method: 'POST' }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['approvals'] });
      queryClient.invalidateQueries({ queryKey: ['orchestrator'] });
    },
  });
}

export function useRejectAction() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (index: number) => fetchApi(`/api/approvals/${index}/reject`, { method: 'POST' }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['approvals'] });
    },
  });
}

// Risk hooks
export function useRiskMetrics() {
  return useQuery<RiskMetrics>({
    queryKey: ['risk', 'metrics'],
    queryFn: () => fetchApi('/api/risk/metrics'),
    refetchInterval: 30000,
  });
}

export function usePositions() {
  return useQuery<PortfolioPosition[]>({
    queryKey: ['risk', 'positions'],
    queryFn: () => fetchApi('/api/risk/positions'),
    refetchInterval: 30000,
  });
}

export function useEmergencyStop() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: () => fetchApi('/api/risk/emergency-stop', { method: 'POST' }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['orchestrator'] });
      queryClient.invalidateQueries({ queryKey: ['agents'] });
    },
  });
}

// Analytics hooks
export function usePerformanceMetrics() {
  return useQuery<PerformanceMetrics>({
    queryKey: ['analytics', 'performance'],
    queryFn: () => fetchApi('/api/analytics/performance'),
    refetchInterval: 60000,
  });
}

export function useAgentPerformance(agentId: string) {
  return useQuery({
    queryKey: ['analytics', 'agent', agentId],
    queryFn: () => fetchApi(`/api/analytics/agent/${agentId}`),
    enabled: !!agentId,
  });
}

// Config hooks
export function useConfig() {
  return useQuery({
    queryKey: ['config'],
    queryFn: () => fetchApi('/api/config'),
  });
}

export function useUpdateConfig() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (config: Partial<{
      max_single_trade_percent: number;
      max_protocol_exposure: number;
      max_drawdown_percent: number;
      min_health_factor: number;
      human_approval_threshold: number;
    }>) => fetchApi('/api/config', {
      method: 'PUT',
      body: JSON.stringify(config),
    }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['config'] });
    },
  });
}

// Backtest hooks
export interface BacktestConfig {
  start_date: string;
  end_date: string;
  initial_capital: number;
  agents_enabled: string[];
  max_single_trade_percent: number;
  max_protocol_exposure_percent: number;
}

export interface BacktestResult {
  status: 'pending' | 'running' | 'completed' | 'failed';
  total_return: number;
  sharpe_ratio: number;
  max_drawdown: number;
  win_rate: number;
  total_trades: number;
  equity_curve: Array<{
    timestamp: string;
    total_value_usd: number;
    pnl: number;
    drawdown: number;
  }>;
}

export function useRunBacktest() {
  const queryClient = useQueryClient();
  
  return useMutation<BacktestResult, Error, BacktestConfig>({
    mutationFn: (config) => fetchApi('/api/backtest/run', {
      method: 'POST',
      body: JSON.stringify(config),
    }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['backtest'] });
    },
  });
}

export function useBacktestResults(id?: string) {
  return useQuery<BacktestResult>({
    queryKey: ['backtest', id],
    queryFn: () => fetchApi(`/api/backtest/${id || 'latest'}`),
    enabled: !!id || true,
  });
}

// WebSocket hook
export function useWebSocket(onMessage: (data: any) => void) {
  const wsUrl = import.meta.env.VITE_WS_URL || 'ws://localhost:8000';
  
  return useQuery({
    queryKey: ['websocket'],
    queryFn: () => {
      return new Promise((resolve, reject) => {
        const ws = new WebSocket(`${wsUrl}/ws`);
        
        ws.onopen = () => {
          console.log('WebSocket connected');
          resolve(ws);
        };
        
        ws.onmessage = (event) => {
          const data = JSON.parse(event.data);
          onMessage(data);
        };
        
        ws.onerror = (error) => {
          console.error('WebSocket error:', error);
          reject(error);
        };
        
        ws.onclose = () => {
          console.log('WebSocket disconnected');
        };
      });
    },
    refetchOnWindowFocus: false,
    retry: 3,
    retryDelay: 1000,
  });
}
