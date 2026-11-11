import React, { useState } from 'react';
import { apiClient, errorMessage } from '../../api/client';
import { usePreferences } from '../../context/PreferencesContext';
import { usePolling, useStockOpen } from '../../hooks';
import { formatNumber } from '../../lib/format';
import type { MarketOverview } from '../../types';
import ChangeText from '../ChangeText';
import ErrorMessage from '../ErrorMessage';
import Loader from '../Loader';
import Sparkline from '../Sparkline';

export const MarketStatusPill: React.FC<{ open: boolean; label: string }> = ({ open, label }) => (
  <span className={`inline-flex items-center gap-2 text-xs font-medium px-2.5 py-1 rounded-btn border ${open ? 'border-up/40 text-up bg-up/10' : 'border-line/20 text-muted'}`}>
    <span className={`w-2 h-2 rounded-full ${open ? 'bg-up animate-pulse' : 'bg-muted'}`} aria-hidden />
    {label}
  </span>
);

const MarketWidget: React.FC<{ bare?: boolean }> = ({ bare }) => {
  const { prefs } = usePreferences();
  const openStock = useStockOpen();
  const [data, setData] = useState<MarketOverview | null>(null);
  const [error, setError] = useState<string | null>(null);

  usePolling(async () => {
    try {
      setData(await apiClient.getMarketOverview());
      setError(null);
    } catch (e) {
      setError(errorMessage(e));
    }
  }, prefs.refresh_seconds);

  const body = (
    <>
      {error && !data && <ErrorMessage message={error} />}
      {!data && !error && <Loader message="Loading market..." />}
      {data && (
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-3">
          {data.indices.map((q) => (
            <button key={q.ticker} type="button" onClick={() => openStock(q.ticker)} className="panel-flat p-3 hover:border-accent/50 transition-colors text-left w-full">
              <p className="text-xs text-muted truncate">{q.name || q.ticker}</p>
              <p className="text-lg font-semibold tabular-nums">{formatNumber(q.price)}</p>
              <div className="flex items-end justify-between gap-2">
                <ChangeText percent={q.change_percent} className="text-xs" />
                <Sparkline values={q.sparkline} width={64} height={24} />
              </div>
            </button>
          ))}
        </div>
      )}
    </>
  );

  if (bare) return body;
  return (
    <section className="panel-card">
      <div className="flex items-center justify-between mb-4">
        <h2 className="font-semibold text-lg">Market overview</h2>
        {data && <MarketStatusPill open={data.status.is_open} label={data.status.label} />}
      </div>
      {body}
    </section>
  );
};

export default MarketWidget;
