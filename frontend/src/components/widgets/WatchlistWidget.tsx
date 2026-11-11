import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { apiClient, errorMessage } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { usePreferences } from '../../context/PreferencesContext';
import { usePolling, useStockOpen } from '../../hooks';
import { formatCompact, formatCurrency } from '../../lib/format';
import type { DailyPrediction, Quote } from '../../types';
import ChangeText from '../ChangeText';
import ErrorMessage from '../ErrorMessage';
import Loader from '../Loader';
import SignalBadge from '../SignalBadge';
import Sparkline from '../Sparkline';
import TickerSearch from '../TickerSearch';

const WatchlistWidget: React.FC = () => {
  const { user, watchlist, addToWatchlist, removeFromWatchlist } = useAuth();
  const { prefs } = usePreferences();
  const openStock = useStockOpen();
  const [quotes, setQuotes] = useState<Record<string, Quote>>({});
  const [signals, setSignals] = useState<Record<string, DailyPrediction>>({});
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const key = watchlist.join(',');

  usePolling(
    async () => {
      if (!watchlist.length) return;
      setLoading(true);
      try {
        const res = await apiClient.getQuotes(watchlist);
        setQuotes(Object.fromEntries(res.quotes.map((q) => [q.ticker, q])));
        setError(null);
      } catch (e) {
        setError(errorMessage(e));
      } finally {
        setLoading(false);
      }
    },
    prefs.refresh_seconds,
    [key],
  );

  useEffect(() => {
    apiClient
      .getDailyPredictions()
      .then((d) => setSignals(Object.fromEntries(d.predictions.map((p) => [p.ticker, p]))))
      .catch(() => undefined);
  }, [key]);

  const add = async (symbol: string) => {
    try {
      await addToWatchlist(symbol);
    } catch (e) {
      setError(errorMessage(e));
    }
  };

  return (
    <section className="panel-card">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
        <h2 className="font-semibold text-lg">Watchlist</h2>
        {user && <TickerSearch placeholder="Add a symbol..." onSelect={add} className="sm:w-64" />}
      </div>

      {!user && (
        <div className="text-center py-8">
          <p className="text-muted mb-4">Log in to build a watchlist that follows you across devices.</p>
          <div className="flex justify-center gap-2">
            <Link to="/login" className="btn-secondary">Log in</Link>
            <Link to="/register" className="btn-primary">Create account</Link>
          </div>
        </div>
      )}

      {user && error && <ErrorMessage message={error} onDismiss={() => setError(null)} />}
      {user && watchlist.length === 0 && <p className="text-muted text-sm py-6 text-center">Your watchlist is empty. Search above to add symbols.</p>}
      {user && watchlist.length > 0 && Object.keys(quotes).length === 0 && loading && <Loader />}

      {user && watchlist.length > 0 && (
        <div className="overflow-x-auto -mx-card px-card">
          <table className="data-table w-full">
            <thead>
              <tr>
                <th>Symbol</th>
                <th className="text-right">Price</th>
                <th className="text-right">Change</th>
                <th className="hidden md:table-cell">30 days</th>
                <th className="hidden sm:table-cell text-right">Volume</th>
                <th>AI 5-day</th>
                <th className="sr-only">Remove</th>
              </tr>
            </thead>
            <tbody>
              {watchlist.map((t) => {
                const q = quotes[t];
                const s = signals[t];
                return (
                  <tr key={t}>
                    <td>
                      <button type="button" onClick={() => openStock(t)} className="font-semibold hover:text-accent">{t}</button>
                      {q?.name && <span className="block text-xs text-muted truncate max-w-[10rem]">{q.name}</span>}
                    </td>
                    <td className="text-right tabular-nums">{q ? formatCurrency(q.price) : '—'}</td>
                    <td className="text-right">{q ? <ChangeText percent={q.change_percent} /> : '—'}</td>
                    <td className="hidden md:table-cell">{q && <Sparkline values={q.sparkline} />}</td>
                    <td className="hidden sm:table-cell text-right tabular-nums text-muted">{q ? formatCompact(q.volume) : '—'}</td>
                    <td>{s ? <SignalBadge signal={s.signal} /> : <span className="text-xs text-muted">Next run</span>}</td>
                    <td className="text-right">
                      <button onClick={() => removeFromWatchlist(t)} className="text-muted hover:text-down text-sm px-2" aria-label={`Remove ${t} from watchlist`}>
                        ✕
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
};

export default WatchlistWidget;
