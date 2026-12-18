import React, { useMemo } from 'react';
import { Area, CartesianGrid, ComposedChart, Line, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { usePreferences } from '../context/PreferencesContext';
import { formatAxisDate, formatCurrency } from '../lib/format';
import type { OHLCVData, PredictionDataPoint } from '../types';

interface ForecastChartProps {
  historicalData: OHLCVData[];
  predictions: PredictionDataPoint[];
  horizon: number;
  confidenceLevel?: number;
}

/** History plus the AI forecast, with the confidence band widening into the future. */
const ForecastChart: React.FC<ForecastChartProps> = ({ historicalData, predictions, horizon, confidenceLevel = 0.9 }) => {
  const { colors } = usePreferences();
  const lookback = horizon <= 3 ? 30 : horizon <= 7 ? 60 : horizon <= 14 ? 90 : 120;

  const chartData = useMemo(() => {
    const hist = historicalData.slice(-lookback);
    const rows: { date: string; historical: number | null; predicted: number | null; band: [number, number] | null }[] = hist.map((d) => ({
      date: d.date,
      historical: d.close,
      predicted: null,
      band: null,
    }));
    if (rows.length) {
      // Join the forecast line to the last real close.
      const last = rows[rows.length - 1];
      last.predicted = last.historical;
      last.band = [last.historical as number, last.historical as number];
    }
    for (const p of predictions) {
      rows.push({ date: p.date, historical: null, predicted: p.predicted_price, band: [p.lower_bound, p.upper_bound] });
    }
    return rows;
  }, [historicalData, predictions, lookback]);

  const lastDate = historicalData[historicalData.length - 1]?.date;
  const pct = Math.round(confidenceLevel * 100);

  return (
    <div className="w-full">
      <ResponsiveContainer width="100%" height={360}>
        <ComposedChart data={chartData} margin={{ top: 5, right: 5, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={colors.grid} vertical={false} />
          <XAxis dataKey="date" tickFormatter={(v) => formatAxisDate(v)} tick={{ fill: colors.muted, fontSize: 11 }} minTickGap={40} axisLine={false} tickLine={false} />
          <YAxis orientation="right" domain={['auto', 'auto']} tickFormatter={(v) => formatCurrency(v)} tick={{ fill: colors.muted, fontSize: 11 }} width={78} axisLine={false} tickLine={false} />
          <Tooltip
            labelStyle={{ color: colors.fg }}
            itemStyle={{ color: colors.fg }}
            formatter={(value: unknown, name: string) => {
              if (Array.isArray(value)) return [`${formatCurrency(value[0])} – ${formatCurrency(value[1])}`, name];
              return [formatCurrency(value as number), name];
            }}
          />
          {lastDate && <ReferenceLine x={lastDate} stroke={colors.muted} strokeDasharray="2 4" label={{ value: 'Today', fill: colors.muted, fontSize: 11, position: 'insideTopLeft' }} />}
          <Area dataKey="band" name={`${pct}% range`} stroke="none" fill={colors.accent} fillOpacity={0.18} isAnimationActive={false} />
          <Line dataKey="historical" name="Actual close" stroke={colors.accent} strokeWidth={2} dot={false} isAnimationActive={false} />
          <Line dataKey="predicted" name="AI forecast" stroke={colors.forecast} strokeWidth={2} strokeDasharray="6 4" dot={{ r: 2.5, fill: colors.forecast }} isAnimationActive={false} />
        </ComposedChart>
      </ResponsiveContainer>
      <div className="mt-3 flex flex-wrap items-center justify-center gap-5 text-xs text-muted">
        <span className="flex items-center gap-2">
          <span className="w-5 h-0.5 bg-accent inline-block" /> Actual close
        </span>
        <span className="flex items-center gap-2">
          <span className="w-5 inline-block border-t-2 border-dashed border-fg" /> AI forecast
        </span>
        <span className="flex items-center gap-2">
          <span className="w-5 h-3 bg-accent/20 inline-block rounded-sm" /> {pct}% confidence range
        </span>
      </div>
    </div>
  );
};

export default ForecastChart;
