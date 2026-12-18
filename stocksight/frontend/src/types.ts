export interface OHLCVData {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface IndicatorData {
  sma_10?: number | null;
  sma_20?: number | null;
  sma_50?: number | null;
  ema_12?: number | null;
  ema_26?: number | null;
  rsi_14?: number | null;
  macd_line?: number | null;
  macd_signal?: number | null;
  macd_histogram?: number | null;
  bollinger_upper?: number | null;
  bollinger_lower?: number | null;
  bollinger_middle?: number | null;
  volatility_10?: number | null;
  volatility_20?: number | null;
}

export interface HistoryDataPoint extends OHLCVData {
  indicators?: IndicatorData | null;
}

export interface HistoryResponse {
  ticker: string;
  period: string;
  interval: string;
  data: HistoryDataPoint[];
  count: number;
  last_updated: string;
}

export interface Quote {
  ticker: string;
  name?: string | null;
  price: number;
  previous_close?: number | null;
  change?: number | null;
  change_percent?: number | null;
  open?: number | null;
  day_high?: number | null;
  day_low?: number | null;
  volume?: number | null;
  market_cap?: number | null;
  year_high?: number | null;
  year_low?: number | null;
  currency?: string | null;
  exchange?: string | null;
  as_of: string;
  sparkline: number[];
}

export interface QuotesResponse {
  quotes: Quote[];
  errors: Record<string, string>;
}

export interface SearchResult {
  symbol: string;
  name: string;
  exchange?: string | null;
  type?: string | null;
}

export interface MarketStatus {
  is_open: boolean;
  label: string;
  now_et: string;
}

export interface MarketOverview {
  status: MarketStatus;
  indices: Quote[];
}

export interface ModelMetrics {
  mae: number;
  rmse: number;
  mape: number;
  directional_accuracy: number;
}

export type BaselineMetrics = ModelMetrics;

export interface PredictionDataPoint {
  date: string;
  predicted_price: number;
  lower_bound: number;
  upper_bound: number;
}

export type Signal = 'Bullish' | 'Bearish' | 'Neutral';

export interface PredictResponse {
  ticker: string;
  model: string;
  horizon: number;
  training_date_range: string;
  training_samples: number;
  last_close: number;
  last_date: string;
  expected_return: number;
  signal: Signal;
  confidence_level: number;
  historical_data: OHLCVData[];
  predictions: PredictionDataPoint[];
  metrics: ModelMetrics;
  baseline_metrics: BaselineMetrics;
  beats_baseline: boolean;
  disclaimer: string;
}

export interface ModelInfo {
  name: string;
  description: string;
}

export interface ModelsResponse {
  models: ModelInfo[];
}

export interface DailyPrediction {
  ticker: string;
  as_of_date: string;
  model: string;
  last_close: number;
  pred_1d: number;
  pred_5d: number;
  lower_5d: number;
  upper_5d: number;
  expected_return_1d: number;
  expected_return_5d: number;
  signal: Signal;
  backtest_dir_accuracy: number;
  beats_baseline: boolean;
  actual_1d?: number | null;
  actual_5d?: number | null;
  /** Calibrated chance of closing higher (pooled model only; null on older forecasts). */
  prob_up_1d?: number | null;
  prob_up_5d?: number | null;
}

export interface DailyPredictionsResponse {
  as_of_date: string | null;
  generated_at: string | null;
  running: boolean;
  predictions: DailyPrediction[];
}

export interface ModelStats {
  evaluated_1d: number;
  hit_rate_1d: number | null;
  /** Baseline: how often "always predict up" was right on the same forecasts. */
  always_up_1d: number | null;
  evaluated_5d: number;
  hit_rate_5d: number | null;
  always_up_5d: number | null;
  within_band_5d: number | null;
  /** Bullish/Bearish calls only. */
  signal_calls_5d: number;
  signal_hit_rate_5d: number | null;
}

export interface ValidationSummary {
  start: string;
  end: string;
  forecasts: number;
  accuracy: number;
  always_up: number;
  range_k: number;
}

export interface TrackRecord extends ModelStats {
  model: string;
  /** How the current model did on the most recent year it was not trained on. */
  backtest: { model: string; as_of: string; trained_on: number; horizons: Record<string, ValidationSummary> } | null;
  earlier_models: (ModelStats & { model: string; first_date: string; last_date: string })[];
  recent: DailyPrediction[];
}

export interface User {
  id: number;
  email: string;
  display_name: string;
  created_at: string;
}

export type WidgetId = 'market' | 'watchlist' | 'picks' | 'quickPredict';

export interface DashboardWidget {
  id: WidgetId;
  visible: boolean;
}

export type ChartRange = '1d' | '5d' | '1mo' | '6mo' | 'ytd' | '1y' | '5y';
export type ModelName = 'ridge' | 'random_forest' | 'gradient_boosting' | 'ensemble';

export interface Preferences {
  theme: 'dark' | 'light' | 'system';
  accent: string;
  font: 'poppins' | 'inter' | 'system' | 'mono';
  density: 'comfortable' | 'compact';
  radius: 'sharp' | 'rounded' | 'round';
  background: 'space' | 'gradient' | 'solid';
  animations: boolean;
  chart_type: 'line' | 'area';
  color_scheme: 'green-red' | 'blue-orange' | 'mono';
  indicators: { sma: boolean; ema: boolean; bollinger: boolean; volume: boolean };
  default_range: ChartRange;
  default_model: ModelName;
  default_horizon: number;
  refresh_seconds: 0 | 30 | 60 | 300;
  stock_open_mode: 'same-tab' | 'new-tab';
  dashboard_widgets: DashboardWidget[];
}
