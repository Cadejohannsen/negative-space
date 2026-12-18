import React, { useCallback, useMemo, useState } from 'react';
import { Area, Bar, CartesianGrid, ComposedChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { apiClient, errorMessage } from '../api/client';
import { usePreferences } from '../context/PreferencesContext';
import { usePolling } from '../hooks';
import { formatAxisDate, formatCompact, formatCurrency, timeAgo } from '../lib/format';
import type { ChartRange, HistoryDataPoint } from '../types';
import ChangeText from './ChangeText';
import ErrorMessage from './ErrorMessage';
import Loader from './Loader';

export const RANGES: { id: ChartRange; label: string; period: string; interval: string }[] = [
  { id: '1d', label: '1D', period: '1d', interval: '5m' },
  { id: '5d', label: '5D', period: '5d', interval: '15m' },
  { id: '1mo', label: '1M', period: '1mo', interval: '1d' },
  { id: '6mo', label: '6M', period: '6mo', interval: '1d' },
  { id: 'ytd', label: 'YTD', period: 'ytd', interval: '1d' },
  { id: '1y', label: '1Y', period: '1y', interval: '1d' },
  { id: '5y', label: '5Y', period: '5y', interval: '1wk' },
];

interface PriceChartProps {
  ticker: string;
  currency?: string | null;
}

type Toggles = { sma: boolean; ema: boolean; bollinger: boolean; volume: boolean };

const PriceChart: React.FC<PriceChartProps> = ({ ticker, currency }) => {
  const { prefs, colors } = usePreferences();
  const [range, setRange] = useState<ChartRange>(prefs.default_range);
  const [toggles, setToggles] = useState<Toggles>(prefs.indicators);
  const [data, setData] = useState<HistoryDataPoint[]>([]);
  const [updated, setUpdated] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const cfg = RANGES.find((r) => r.id === range) ?? RANGES[3];
  const intraday = cfg.interval !== '1d' && cfg.interval !== '1wk';

  const load = useCallback(async () => {
    try {
      const res = await apiClient.getHistory(ticker, cfg.period, cfg.interval);
      setData(res.data);
      setUpdated(res.last_updated);
      setError(null);
    } catch (e) {
      setError(errorMessage(e, 'Could not load price history.'));
    } finally {
      setLoading(false);
    }
  }, [ticker, cfg.period, cfg.interval]);

  // Intraday ranges refresh on the user's chosen interval; daily ranges every 5 minutes.
  usePolling(
    () => {
      setLoading((l) => l || data.length === 0);
      return load();
    },
    prefs.refresh_seconds ? (intraday ? prefs.refresh_seconds : 300) : 0,
    [load],
  );

  const chartData = useMemo(
    () =>
      data.map((d) => ({
        date: d.date,
        close: d.close,
        volume: d.volume,
        sma20: d.indicators?.sma_20 ?? null,
        sma50: d.indicators?.sma_50 ?? null,
        ema12: d.indicators?.ema_12 ?? null,
        ema26: d.indicators?.ema_26 ?? null,
        band:
          d.indicators?.bollinger_lower != null && d.indicators?.bollinger_upper != null
            ? [d.indicators.bollinger_lower, d.indicators.bollinger_upper]
            : null,
      })),
    [data],
  );

  const first = data[0]?.close;
  const last = data[data.length - 1]?.close;
  const change = first && last ? last - first : null;
  const changePct = first && last ? ((last - first) / first) * 100 : null;
  const maxVolume = Math.max(1, ...data.map((d) => d.volume));
  const hasIndicators = data.some((d) => d.indicators?.sma_20 != null);
  const money = (v: number) => formatCurrency(v, currency || 'USD');

  const toggle = (k: keyof Toggles) => setToggles((t) => ({ ...t, [k]: !t[k] }));
  const indicatorButtons: { key: keyof Toggles; label: string; disabled?: boolean }[] = [
    { key: 'sma', label: 'SMA 20/50', disabled: !hasIndicators },
    { key: 'ema', label: 'EMA 12/26', disabled: !hasIndicators },
    { key: 'bollinger', label: 'Bollinger', disabled: !hasIndicators },
    { key: 'volume', label: 'Volume' },
  ];

  return (
    <div className="w-full">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div className="flex flex-wrap gap-1" role="group" aria-label="Chart range">
          {RANGES.map((r) => (
            <button key={r.id} onClick={() => { setLoading(true); setRange(r.id); }} className={`chip px-2.5 py-1 ${range === r.id ? 'chip-active' : ''}`} aria-pressed={range === r.id}>
              {r.label}
            </button>
          ))}
        </div>
        <div className="flex flex-wrap gap-1" role="group" aria-label="Indicators">
          {indicatorButtons.map((b) => (
            <button
              key={b.key}
              onClick={() => toggle(b.key)}
              disabled={b.disabled}
              title={b.disabled ? 'Not enough data points for indicators at this range' : undefined}
              className={`chip px-2.5 py-1 text-xs ${toggles[b.key] && !b.disabled ? 'chip-active' : ''} disabled:opacity-40`}
              aria-pressed={toggles[b.key]}
            >
              {b.label}
            </button>
          ))}
        </div>
      </div>

      <div className="flex items-baseline justify-between mb-2 text-sm">
        <span className="text-muted">
          {cfg.label} change: <ChangeText change={change} percent={changePct} />
        </span>
        {updated && <span className="text-xs text-muted">Updated {timeAgo(updated)}</span>}
      </div>

      {error && <ErrorMessage message={error} onRetry={load} />}
      {loading && data.length === 0 ? (
        <div className="h-[380px] flex items-center justify-center">
          <Loader message="Loading chart..." />
        </div>
      ) : (
        <div className={`transition-opacity ${loading ? 'opacity-60' : ''}`}>
          <ResponsiveContainer width="100%" height={380}>
            <ComposedChart data={chartData} margin={{ top: 5, right: 5, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="priceFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={colors.accent} stopOpacity={0.35} />
                  <stop offset="100%" stopColor={colors.accent} stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke={colors.grid} vertical={false} />
              <XAxis dataKey="date" tickFormatter={(v) => formatAxisDate(v, range === '5y')} tick={{ fill: colors.muted, fontSize: 11 }} minTickGap={40} axisLine={false} tickLine={false} />
              <YAxis yAxisId="price" orientation="right" domain={['auto', 'auto']} tickFormatter={(v) => money(v)} tick={{ fill: colors.muted, fontSize: 11 }} width={78} axisLine={false} tickLine={false} />
              <YAxis yAxisId="vol" hide domain={[0, maxVolume * 4]} />
              <Tooltip
                labelFormatter={(v) => String(v)}
                labelStyle={{ color: colors.fg }}
                itemStyle={{ color: colors.fg }}
                formatter={(value: unknown, name: string) => {
                  if (name === 'Volume') return [formatCompact(value as number), name];
                  if (Array.isArray(value)) return [`${money(value[0])} – ${money(value[1])}`, name];
                  return [money(value as number), name];
                }}
              />
              {toggles.volume && <Bar yAxisId="vol" dataKey="volume" name="Volume" fill={colors.muted} opacity={0.25} isAnimationActive={false} />}
              {toggles.bollinger && hasIndicators && (
                <Area yAxisId="price" dataKey="band" name="Bollinger" stroke={colors.muted} strokeOpacity={0.4} fill={colors.muted} fillOpacity={0.08} isAnimationActive={false} connectNulls />
              )}
              {prefs.chart_type === 'area' ? (
                <Area yAxisId="price" type="monotone" dataKey="close" name="Close" stroke={colors.accent} strokeWidth={2} fill="url(#priceFill)" dot={false} isAnimationActive={false} />
              ) : (
                <Line yAxisId="price" type="monotone" dataKey="close" name="Close" stroke={colors.accent} strokeWidth={2} dot={false} isAnimationActive={false} />
              )}
              {toggles.sma && hasIndicators && <Line yAxisId="price" dataKey="sma20" name="SMA 20" stroke="#38bdf8" dot={false} strokeWidth={1.25} isAnimationActive={false} connectNulls />}
              {toggles.sma && hasIndicators && <Line yAxisId="price" dataKey="sma50" name="SMA 50" stroke="#a78bfa" dot={false} strokeWidth={1.25} isAnimationActive={false} connectNulls />}
              {toggles.ema && hasIndicators && <Line yAxisId="price" dataKey="ema12" name="EMA 12" stroke="#facc15" dot={false} strokeWidth={1.25} strokeDasharray="4 3" isAnimationActive={false} connectNulls />}
              {toggles.ema && hasIndicators && <Line yAxisId="price" dataKey="ema26" name="EMA 26" stroke="#f472b6" dot={false} strokeWidth={1.25} strokeDasharray="4 3" isAnimationActive={false} connectNulls />}
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
};

export default PriceChart;
