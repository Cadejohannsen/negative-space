import React, { useMemo, useState } from 'react';
import { apiClient, errorMessage } from '../api/client';
import Disclaimer from '../components/Disclaimer';
import ErrorMessage from '../components/ErrorMessage';
import { PageContainer, PageTitle } from '../components/Layout';
import Loader from '../components/Loader';
import SignalBadge from '../components/SignalBadge';
import { useAuth } from '../context/AuthContext';
import { usePolling, useStockOpen } from '../hooks';
import { formatCurrency, formatLongDate, formatPercent, formatReturn, timeAgo } from '../lib/format';
import { MODEL_LABELS } from '../lib/theme';
import type { DailyPrediction, DailyPredictionsResponse, Signal, TrackRecord } from '../types';

type SortKey = 'ticker' | 'last_close' | 'expected_return_1d' | 'expected_return_5d' | 'prob_up_5d' | 'backtest_dir_accuracy';

const COLUMNS: { key: SortKey; label: string; right?: boolean }[] = [
  { key: 'ticker', label: 'Symbol' },
  { key: 'last_close', label: 'Close', right: true },
  { key: 'expected_return_1d', label: 'Next day', right: true },
  { key: 'expected_return_5d', label: '5 days', right: true },
  { key: 'prob_up_5d', label: 'Chance up (5d)', right: true },
  { key: 'backtest_dir_accuracy', label: 'Backtest hit rate', right: true },
];

/** Daily-forecast models, including ones the stock page cannot pick. */
const DAILY_MODEL_LABELS: Record<string, string> = { ...MODEL_LABELS, pooled_gbm: 'Calibrated pooled model' };
const modelLabel = (m: string) => DAILY_MODEL_LABELS[m] ?? m;

/** Number scored, plus the always-up baseline so a hit rate can be judged at a glance. */
const vsBaseline = (scored: number, baseline: number | null) =>
  `${scored} scored${baseline != null ? ` · always-up ${baseline}%` : ''}`;

const StatCard: React.FC<{ label: string; value: string; note: string }> = ({ label, value, note }) => (
  <div className="panel-flat p-4">
    <p className="text-xs text-muted">{label}</p>
    <p className="text-2xl font-semibold tabular-nums mt-1">{value}</p>
    <p className="text-xs text-muted mt-1">{note}</p>
  </div>
);

const Predictions: React.FC = () => {
  const { user, watchlist } = useAuth();
  const openStock = useStockOpen();
  const [data, setData] = useState<DailyPredictionsResponse | null>(null);
  const [record, setRecord] = useState<TrackRecord | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [filter, setFilter] = useState<'All' | Signal | 'Watchlist'>('All');
  const [query, setQuery] = useState('');
  const [sort, setSort] = useState<{ key: SortKey; dir: 1 | -1 }>({ key: 'expected_return_5d', dir: -1 });

  const load = async () => {
    try {
      const [d, r] = await Promise.all([apiClient.getDailyPredictions(), apiClient.getTrackRecord()]);
      setData(d);
      setRecord(r);
      setError(null);
    } catch (e) {
      setError(errorMessage(e));
    }
  };

  usePolling(load, data?.running || data?.predictions.length === 0 ? 20 : 0, [data?.running]);

  const refresh = async () => {
    try {
      const res = await apiClient.refreshDailyPredictions();
      setNotice(res.started ? 'Generating fresh predictions. This page updates automatically.' : res.reason ?? null);
      if (res.started) setData((d) => (d ? { ...d, running: true } : d));
    } catch (e) {
      setNotice(errorMessage(e));
    }
  };

  const rows = useMemo(() => {
    let list: DailyPrediction[] = data?.predictions ?? [];
    if (filter === 'Watchlist') list = list.filter((p) => watchlist.includes(p.ticker));
    else if (filter !== 'All') list = list.filter((p) => p.signal === filter);
    if (query.trim()) list = list.filter((p) => p.ticker.includes(query.trim().toUpperCase()));
    return [...list].sort((a, b) => {
      const av = a[sort.key] ?? -1;
      const bv = b[sort.key] ?? -1;
      return (typeof av === 'string' ? av.localeCompare(bv as string) : (av as number) - (bv as number)) * sort.dir;
    });
  }, [data, filter, query, sort, watchlist]);

  const counts = useMemo(() => {
    const c = { Bullish: 0, Bearish: 0, Neutral: 0 };
    data?.predictions.forEach((p) => (c[p.signal] += 1));
    return c;
  }, [data]);

  const setSortKey = (key: SortKey) => setSort((s) => ({ key, dir: s.key === key ? ((-s.dir) as 1 | -1) : key === 'ticker' ? 1 : -1 }));

  return (
    <PageContainer>
      <PageTitle
        title="AI Predictions"
        subtitle={
          data?.as_of_date ? (
            <>
              Forecasts from the <strong className="text-fg">{formatLongDate(data.as_of_date)}</strong> close
              {data.generated_at && <> · generated {timeAgo(data.generated_at)}</>}
              {data.predictions[0] && <> · model: {modelLabel(data.predictions[0].model)}</>}
            </>
          ) : (
            'New forecasts are published automatically after every trading day.'
          )
        }
        actions={user && <button onClick={refresh} className="btn-secondary" disabled={data?.running}>{data?.running ? 'Generating...' : 'Check for new data'}</button>}
      />

      <div className="space-y-gap">
        {notice && <div className="panel-flat p-3 text-sm text-muted">{notice}</div>}
        {error && <ErrorMessage message={error} onRetry={load} />}
        {!data && !error && <Loader size="large" message="Loading predictions..." />}

        {data && data.predictions.length === 0 && (
          <div className="panel-card text-center py-12">
            <Loader />
            <p className="text-muted">The AI is downloading today's prices and training its models. This usually takes under a minute.</p>
          </div>
        )}

        {data && data.predictions.length > 0 && (
          <section className="panel-card">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 mb-4">
              <div className="flex flex-wrap gap-1" role="group" aria-label="Filter by signal">
                {(['All', 'Bullish', 'Bearish', 'Neutral'] as const).map((f) => (
                  <button key={f} onClick={() => setFilter(f)} className={`chip ${filter === f ? 'chip-active' : ''}`} aria-pressed={filter === f}>
                    {f}
                    {f !== 'All' && <span className="ml-1 opacity-70">{counts[f]}</span>}
                  </button>
                ))}
                {user && (
                  <button onClick={() => setFilter('Watchlist')} className={`chip ${filter === 'Watchlist' ? 'chip-active' : ''}`} aria-pressed={filter === 'Watchlist'}>
                    My watchlist
                  </button>
                )}
              </div>
              <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Filter symbols..." className="input-field md:w-56 py-2 text-sm" aria-label="Filter symbols" />
            </div>

            <div className="overflow-x-auto -mx-card px-card">
              <table className="data-table w-full">
                <thead>
                  <tr>
                    {COLUMNS.map((c) => (
                      <th key={c.key} className={c.right ? 'text-right' : ''} aria-sort={sort.key === c.key ? (sort.dir === 1 ? 'ascending' : 'descending') : 'none'}>
                        <button onClick={() => setSortKey(c.key)} className="uppercase tracking-wider hover:text-fg">
                          {c.label} {sort.key === c.key ? (sort.dir === 1 ? '↑' : '↓') : ''}
                        </button>
                      </th>
                    ))}
                    <th className="text-right">5-day range</th>
                    <th>Signal</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((p) => (
                    <tr key={p.ticker}>
                      <td>
                        <button type="button" onClick={() => openStock(p.ticker)} className="font-semibold hover:text-accent">{p.ticker}</button>
                      </td>
                      <td className="text-right tabular-nums">{formatCurrency(p.last_close)}</td>
                      <td className="text-right tabular-nums">
                        {formatCurrency(p.pred_1d)} <span className={p.expected_return_1d >= 0 ? 'text-up' : 'text-down'}>({formatReturn(p.expected_return_1d)})</span>
                      </td>
                      <td className="text-right tabular-nums">
                        {formatCurrency(p.pred_5d)} <span className={p.expected_return_5d >= 0 ? 'text-up' : 'text-down'}>({formatReturn(p.expected_return_5d)})</span>
                      </td>
                      <td className="text-right tabular-nums">{p.prob_up_5d != null ? `${(p.prob_up_5d * 100).toFixed(0)}%` : '—'}</td>
                      <td className={`text-right tabular-nums ${p.backtest_dir_accuracy > 50 ? 'text-fg' : 'text-muted'}`}>{formatPercent(p.backtest_dir_accuracy, 1, false)}</td>
                      <td className="text-right tabular-nums text-muted text-xs">
                        {formatCurrency(p.lower_5d)} – {formatCurrency(p.upper_5d)}
                      </td>
                      <td><SignalBadge signal={p.signal} /></td>
                    </tr>
                  ))}
                  {rows.length === 0 && (
                    <tr>
                      <td colSpan={8} className="text-center text-muted py-8">No predictions match this filter.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
            <p className="text-xs text-muted mt-4">
              Your watchlist symbols are added to the daily run automatically. "Chance up" is the model's calibrated probability that the
              price is higher in 5 trading days; it only calls a stock Bullish or Bearish at 55% or more. The backtest hit rate is how often
              it called the next-day direction right over the past year, using a copy of the model that had not seen that year.
            </p>
          </section>
        )}

        {record && (
          <section className="panel-card">
            <h2 className="font-semibold text-lg mb-1">Track record</h2>
            <p className="text-xs text-muted mb-4">
              Every published forecast from the {modelLabel(record.model).toLowerCase()} is scored against the real closing price once it is known.
              "Always-up" is how often simply guessing "up" was right on the same forecasts: the bar any model has to clear.
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 mb-4">
              <StatCard label="Next-day direction correct" value={record.hit_rate_1d != null ? `${record.hit_rate_1d}%` : '—'} note={vsBaseline(record.evaluated_1d, record.always_up_1d)} />
              <StatCard label="5-day direction correct" value={record.hit_rate_5d != null ? `${record.hit_rate_5d}%` : '—'} note={vsBaseline(record.evaluated_5d, record.always_up_5d)} />
              <StatCard label="5-day close inside range" value={record.within_band_5d != null ? `${record.within_band_5d}%` : '—'} note="Target is about 90%" />
              <StatCard label="Bullish / Bearish calls right" value={record.signal_hit_rate_5d != null ? `${record.signal_hit_rate_5d}%` : '—'} note={`${record.signal_calls_5d} calls scored (5 days)`} />
            </div>
            {record.backtest?.horizons?.['1d'] && (
              <p className="text-xs text-muted mb-2">
                Checked on the past year ({formatLongDate(record.backtest.horizons['1d'].start)} – {formatLongDate(record.backtest.horizons['1d'].end)})
                with a copy of the model that had not seen it: next day {record.backtest.horizons['1d'].accuracy}% right
                (always-up {record.backtest.horizons['1d'].always_up}%)
                {record.backtest.horizons['5d'] && <>, 5 days {record.backtest.horizons['5d'].accuracy}% (always-up {record.backtest.horizons['5d'].always_up}%)</>}.
              </p>
            )}
            {record.earlier_models.map((m) => (
              <p key={m.model} className="text-xs text-muted mb-2">
                Earlier model ({modelLabel(m.model)}, {formatLongDate(m.first_date)} – {formatLongDate(m.last_date)}):
                next day {m.hit_rate_1d ?? '—'}% of {m.evaluated_1d} (always-up {m.always_up_1d ?? '—'}%),
                5 days {m.hit_rate_5d ?? '—'}% of {m.evaluated_5d}, inside range {m.within_band_5d ?? '—'}%.
              </p>
            ))}
            <div className="mb-4" />
            {record.recent.length === 0 ? (
              <p className="text-sm text-muted">Scores appear after the first trading day following a forecast.</p>
            ) : (
              <div className="overflow-x-auto -mx-card px-card">
                <table className="data-table w-full">
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Symbol</th>
                      <th>Model</th>
                      <th className="text-right">Close</th>
                      <th className="text-right">Called next day</th>
                      <th className="text-right">Actual</th>
                      <th>Result</th>
                    </tr>
                  </thead>
                  <tbody>
                    {record.recent.slice(0, 25).map((r) => {
                      const hit = r.actual_1d != null && (r.pred_1d - r.last_close) * (r.actual_1d - r.last_close) > 0;
                      return (
                        <tr key={`${r.ticker}-${r.as_of_date}-${r.model}`}>
                          <td>{formatLongDate(r.as_of_date)}</td>
                          <td className="font-semibold">{r.ticker}</td>
                          <td className="text-xs text-muted">{modelLabel(r.model)}</td>
                          <td className="text-right tabular-nums">{formatCurrency(r.last_close)}</td>
                          <td className="text-right tabular-nums">{formatCurrency(r.pred_1d)}</td>
                          <td className="text-right tabular-nums">{formatCurrency(r.actual_1d)}</td>
                          <td className={hit ? 'text-up' : 'text-down'}>{hit ? '✓ Right direction' : '✗ Wrong direction'}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        )}

        <Disclaimer />
      </div>
    </PageContainer>
  );
};

export default Predictions;
