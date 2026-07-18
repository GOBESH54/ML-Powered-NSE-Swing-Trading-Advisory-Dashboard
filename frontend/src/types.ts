export interface ScanSummary {
  total_universe: number;
  history_loaded: number;
  liquid_pass: number;
  setup_detected: number;
  atr_pass: number;
  final_candidates: number;
}

export interface Candidate {
  symbol: string;
  sector: string;
  probability: number;
  rank_score: number;
  entry_price: number;
  stop_loss: number;
  target_low: number;
  target_high: number;
  position_size: number;
  trend_strength: number;
  sector_strength: number;
  confirmation_strength: number;
  explanation: string;
}

export interface BacktestStats {
  cagr: number;
  max_drawdown: number;
  sharpe: number;
  win_rate: number;
  expectancy_r: number;
}

export interface DashboardPayload {
  run_date: string;
  market_regime: string;
  message?: string;
  scan_summary?: ScanSummary;
  candidates?: Candidate[];
  correlation_warnings?: [string, string, number][];
  backtest?: BacktestStats;
  cv_score_mean?: number;
  output_dir?: string;
}
