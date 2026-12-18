import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { apiClient, errorMessage } from '../../api/client';
import { usePolling, useStockOpen } from '../../hooks';
import { formatCurrency, formatLongDate, formatReturn } from '../../lib/format';
import type { DailyPrediction, DailyPredictionsResponse } from '../../types';
import ErrorMessage from '../ErrorMessage';
import Loader from '../Loader';
import SignalBadge from '../SignalBadge';

const PickRow: React.FC<{ p: DailyPrediction }> = ({ p }) => {
  const openStock = useStockOpen();
  return (
    <button type="button" onClick={() => openStock(p.ticker)} className="w-full flex items-center justify-between gap-3 py-2 px-2 -mx-2 rounded-btn hover:bg-line/5 text-left">
      <div className="min-w-0">
        <p className="font-semibold text-sm">{p.ticker}</p>
        <p className="text-xs text-muted tabular-nums">
          {formatCurrency(p.last_close)} → {formatCurrency(p.pred_5d)}
        </p>
      </div>
      <div className="text-right">
        <p className={`text-sm font-semibold tabular-nums ${p.expected_return_5d >= 0 ? 'text-up' : 'text-down'}`}>{formatReturn(p.expected_return_5d)}</p>
        <SignalBadge signal={p.signal} />
      </div>
    </button>
  );
};

const PicksWidget: React.FC<{ count?: number }> = ({ count = 4 }) => {
  const [data, setData] = useState<DailyPredictionsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Re-check every 30 s only while today's run is still being generated.
  usePolling(
    async () => {
      try {
        setData(await apiClient.getDailyPredictions());
        setError(null);
      } catch (e) {
        setError(errorMessage(e));
      }
    },
    data?.running || (data && data.predictions.length === 0) ? 30 : 0,
    [data?.running, data?.predictions.length],
  );

  const sorted = [...(data?.predictions ?? [])].sort((a, b) => b.expected_return_5d - a.expected_return_5d);
  const bulls = sorted.filter((p) => p.expected_return_5d > 0).slice(0, count);
  const bears = sorted.filter((p) => p.expected_return_5d < 0).reverse().slice(0, count);

  return (
    <section className="panel-card">
      <div className="flex items-center justify-between mb-1">
        <h2 className="font-semibold text-lg">Today's AI picks</h2>
        <Link to="/predictions" className="text-sm text-accent hover:underline">All predictions →</Link>
      </div>
      <p className="text-xs text-muted mb-4">
        {data?.as_of_date ? `5-day forecasts from the ${formatLongDate(data.as_of_date)} close` : 'Forecasts refresh after every trading day'}
      </p>
      {error && <ErrorMessage message={error} />}
      {!data && !error && <Loader />}
      {data && data.predictions.length === 0 && (
        <div className="text-center py-6">
          <Loader size="small" />
          <p className="text-sm text-muted">The AI is generating today's predictions. This takes about a minute.</p>
        </div>
      )}
      {data && data.predictions.length > 0 && (
        <div className="grid sm:grid-cols-2 gap-x-6">
          <div>
            <p className="text-xs uppercase tracking-wider text-up mb-1">Most bullish</p>
            {bulls.length ? bulls.map((p) => <PickRow key={p.ticker} p={p} />) : <p className="text-sm text-muted py-2">None today</p>}
          </div>
          <div>
            <p className="text-xs uppercase tracking-wider text-down mb-1 mt-3 sm:mt-0">Most bearish</p>
            {bears.length ? bears.map((p) => <PickRow key={p.ticker} p={p} />) : <p className="text-sm text-muted py-2">None today</p>}
          </div>
        </div>
      )}
    </section>
  );
};

export default PicksWidget;
