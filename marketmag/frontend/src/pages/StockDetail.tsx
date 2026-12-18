import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { apiClient, errorMessage } from '../api/client';
import ChangeText from '../components/ChangeText';
import Disclaimer from '../components/Disclaimer';
import ErrorMessage from '../components/ErrorMessage';
import ForecastChart from '../components/ForecastChart';
import { PageContainer } from '../components/Layout';
import Loader from '../components/Loader';
import MetricsCard from '../components/MetricsCard';
import PriceChart from '../components/PriceChart';
import SignalBadge from '../components/SignalBadge';
import WatchButton from '../components/WatchButton';
import { usePreferences } from '../context/PreferencesContext';
import { usePolling } from '../hooks';
import { formatCompact, formatCurrency, formatLongDate, formatReturn, timeAgo } from '../lib/format';
import { MODEL_LABELS } from '../lib/theme';
import type { DailyPrediction, ModelName, PredictResponse, Quote } from '../types';

const HORIZONS = [1, 3, 5, 7, 14, 30];

const Stat: React.FC<{ label: string; value: React.ReactNode }> = ({ label, value }) => (
  <div>
    <p className="text-xs text-muted">{label}</p>
    <p className="text-sm font-medium tabular-nums">{value}</p>
  </div>
);

const StockDetail: React.FC = () => {
  const { ticker: rawTicker = '' } = useParams();
  const ticker = rawTicker.toUpperCase();
  const [params, setParams] = useSearchParams();
  const { prefs } = usePreferences();

  const [quote, setQuote] = useState<Quote | null>(null);
  const [quoteError, setQuoteError] = useState<string | null>(null);
  const [quoteTime, setQuoteTime] = useState<string | null>(null);

  const initialModel = (params.get('model') as ModelName) || prefs.default_model;
  const [model, setModel] = useState<ModelName>(initialModel in MODEL_LABELS ? initialModel : prefs.default_model);
  const [horizon, setHorizon] = useState<number>(Number(params.get('horizon')) || prefs.default_horizon);
  const [forecast, setForecast] = useState<PredictResponse | null>(null);
  const [forecastError, setForecastError] = useState<string | null>(null);
  const [forecastLoading, setForecastLoading] = useState(false);
  const [history, setHistory] = useState<DailyPrediction[]>([]);

  useEffect(() => {
    document.title = `${ticker} · MarketMag`;
    setQuote(null);
    setForecast(null);
    setQuoteError(null);
    apiClient.getTickerPredictions(ticker).then(setHistory).catch(() => setHistory([]));
    return () => {
      document.title = 'MarketMag - Stock Prediction';
    };
  }, [ticker]);

  usePolling(
    async () => {
      try {
        setQuote(await apiClient.getQuote(ticker));
        setQuoteTime(new Date().toISOString());
        setQuoteError(null);
      } catch (e) {
        setQuoteError(errorMessage(e, `Could not load ${ticker}.`));
      }
    },
    prefs.refresh_seconds,
    [ticker],
  );

  const runForecast = useCallback(async () => {
    setForecastLoading(true);
    setForecastError(null);
    try {
      setForecast(await apiClient.getPrediction(ticker, horizon, model));
    } catch (e) {
      setForecastError(errorMessage(e, 'Prediction failed.'));
    } finally {
      setForecastLoading(false);
    }
  }, [ticker, horizon, model]);

  // Scroll to the forecast when linked from Quick predict, once the page content exists.
  const wantScroll = useRef(window.location.hash === '#forecast');
  const hasQuote = quote !== null;
  useEffect(() => {
    if (hasQuote && wantScroll.current) {
      wantScroll.current = false;
      window.setTimeout(() => document.getElementById('forecast')?.scrollIntoView({ behavior: 'smooth' }), 100);
    }
  }, [hasQuote]);

  // Run a forecast automatically when the page opens or the settings change.
  useEffect(() => {
    runForecast();
    setParams((p) => {
      p.set('horizon', String(horizon));
      p.set('model', model);
      return p;
    }, { replace: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [runForecast]);

  const currency = quote?.currency || 'USD';
  const last = forecast?.predictions[forecast.predictions.length - 1];

  return (
    <PageContainer>
      <Link to="/dashboard" className="text-sm text-muted hover:text-fg">← Dashboard</Link>

      {quoteError && !quote && (
        <div className="mt-6 space-y-4">
          <ErrorMessage message={quoteError} />
          <p className="text-muted text-sm">Check the symbol or try another, such as AAPL or MSFT.</p>
        </div>
      )}

      {!quote && !quoteError && <Loader size="large" message={`Loading ${ticker}...`} />}

      {quote && (
        <div className="space-y-gap mt-4">
          <section className="panel-card">
            <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
              <div>
                <div className="flex items-center gap-3 flex-wrap">
                  <h1 className="font-head text-4xl md:text-5xl leading-none">{ticker}</h1>
                  {quote.exchange && <span className="text-xs text-muted border border-line/20 rounded-btn px-2 py-0.5">{quote.exchange}</span>}
                </div>
                <p className="text-muted mt-1">{quote.name}</p>
                <div className="flex items-baseline gap-3 mt-4 flex-wrap">
                  <span className="text-4xl font-semibold tabular-nums">{formatCurrency(quote.price, currency)}</span>
                  <ChangeText change={quote.change} percent={quote.change_percent} className="text-lg" />
                </div>
                <p className="text-xs text-muted mt-1">
                  Last bar {formatLongDate(quote.as_of)} · refreshed {timeAgo(quoteTime)} · Yahoo Finance
                </p>
              </div>
              <WatchButton ticker={ticker} />
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4 mt-6 pt-4 border-t border-line/10">
              <Stat label="Open" value={formatCurrency(quote.open, currency)} />
              <Stat label="Previous close" value={formatCurrency(quote.previous_close, currency)} />
              <Stat label="Day range" value={`${formatCurrency(quote.day_low, currency)} – ${formatCurrency(quote.day_high, currency)}`} />
              <Stat label="52-week range" value={quote.year_low ? `${formatCurrency(quote.year_low, currency)} – ${formatCurrency(quote.year_high, currency)}` : '—'} />
              <Stat label="Volume" value={formatCompact(quote.volume)} />
              <Stat label="Market cap" value={quote.market_cap ? `$${formatCompact(quote.market_cap)}` : '—'} />
            </div>
          </section>

          <section className="panel-card">
            <h2 className="font-semibold text-lg mb-4">Price history</h2>
            <PriceChart ticker={ticker} currency={currency} />
          </section>

          <section id="forecast" className="panel-card scroll-mt-24">
            <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-4 mb-5">
              <div>
                <h2 className="font-semibold text-lg">AI forecast</h2>
                <p className="text-xs text-muted">Trained on two years of daily closes, newest bar included.</p>
              </div>
              <div className="flex flex-wrap items-end gap-3">
                <div>
                  <label htmlFor="f-model" className="label text-xs">Model</label>
                  <select id="f-model" value={model} onChange={(e) => setModel(e.target.value as ModelName)} className="input-field py-2 text-sm" disabled={forecastLoading}>
                    {(Object.keys(MODEL_LABELS) as ModelName[]).map((m) => (
                      <option key={m} value={m}>{MODEL_LABELS[m]}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label htmlFor="f-horizon" className="label text-xs">Horizon</label>
                  <select id="f-horizon" value={horizon} onChange={(e) => setHorizon(Number(e.target.value))} className="input-field py-2 text-sm" disabled={forecastLoading}>
                    {HORIZONS.map((h) => (
                      <option key={h} value={h}>{h} trading day{h > 1 ? 's' : ''}</option>
                    ))}
                  </select>
                </div>
                <button onClick={runForecast} disabled={forecastLoading} className="btn-primary py-2">
                  {forecastLoading ? 'Running...' : 'Re-run'}
                </button>
              </div>
            </div>

            {forecastError && <ErrorMessage message={forecastError} onRetry={runForecast} />}
            {forecastLoading && !forecast && <Loader message="Training model on the latest data..." />}

            {forecast && (
              <div className={`space-y-gap transition-opacity ${forecastLoading ? 'opacity-50' : ''}`}>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  <div className="panel-flat p-4">
                    <p className="text-xs text-muted mb-1">Signal</p>
                    <SignalBadge signal={forecast.signal} size="md" />
                  </div>
                  <div className="panel-flat p-4">
                    <p className="text-xs text-muted mb-1">Target in {forecast.horizon} day{forecast.horizon > 1 ? 's' : ''}</p>
                    <p className="text-xl font-semibold tabular-nums">{formatCurrency(last?.predicted_price, currency)}</p>
                  </div>
                  <div className="panel-flat p-4">
                    <p className="text-xs text-muted mb-1">Expected move</p>
                    <p className={`text-xl font-semibold tabular-nums ${forecast.expected_return >= 0 ? 'text-up' : 'text-down'}`}>{formatReturn(forecast.expected_return)}</p>
                  </div>
                  <div className="panel-flat p-4">
                    <p className="text-xs text-muted mb-1">{Math.round(forecast.confidence_level * 100)}% range</p>
                    <p className="text-sm font-semibold tabular-nums">
                      {formatCurrency(last?.lower_bound, currency)} – {formatCurrency(last?.upper_bound, currency)}
                    </p>
                  </div>
                </div>
                <ForecastChart historicalData={forecast.historical_data} predictions={forecast.predictions} horizon={forecast.horizon} confidenceLevel={forecast.confidence_level} />
                <div>
                  <h3 className="font-semibold mb-3">How accurate is {MODEL_LABELS[forecast.model as ModelName] ?? forecast.model} on {ticker}?</h3>
                  <MetricsCard metrics={forecast.metrics} baselineMetrics={forecast.baseline_metrics} beatsBaseline={forecast.beats_baseline} />
                  <p className="text-xs text-muted mt-3">
                    Training data {forecast.training_date_range} · {forecast.training_samples} training days · forecasts start after the {formatLongDate(forecast.last_date)} bar
                  </p>
                </div>
              </div>
            )}
          </section>

          {history.length > 0 && (
            <section className="panel-card">
              <h2 className="font-semibold text-lg mb-1">Daily AI calls for {ticker}</h2>
              <p className="text-xs text-muted mb-4">Each row is the forecast published after that day's close, with the real outcome once it is known.</p>
              <div className="overflow-x-auto">
                <table className="data-table w-full">
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th className="text-right">Close</th>
                      <th className="text-right">1-day call</th>
                      <th className="text-right">Actual</th>
                      <th className="text-right">5-day call</th>
                      <th className="text-right">Actual</th>
                      <th>Signal</th>
                    </tr>
                  </thead>
                  <tbody>
                    {history.map((h) => (
                      <tr key={h.as_of_date + h.model}>
                        <td>{formatLongDate(h.as_of_date)}</td>
                        <td className="text-right tabular-nums">{formatCurrency(h.last_close)}</td>
                        <td className="text-right tabular-nums">{formatCurrency(h.pred_1d)}</td>
                        <td className="text-right tabular-nums">{h.actual_1d ? formatCurrency(h.actual_1d) : <span className="text-muted">pending</span>}</td>
                        <td className="text-right tabular-nums">{formatCurrency(h.pred_5d)}</td>
                        <td className="text-right tabular-nums">{h.actual_5d ? formatCurrency(h.actual_5d) : <span className="text-muted">pending</span>}</td>
                        <td><SignalBadge signal={h.signal} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          <Disclaimer />
        </div>
      )}
    </PageContainer>
  );
};

export default StockDetail;
