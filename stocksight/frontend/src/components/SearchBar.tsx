import React, { useState } from 'react';
import { usePreferences } from '../context/PreferencesContext';
import { useStockOpen } from '../hooks';
import { validateTicker } from '../lib/format';
import { MODEL_LABELS } from '../lib/theme';
import type { ModelName } from '../types';

const POPULAR_TICKERS = ['AAPL', 'MSFT', 'NVDA', 'GOOGL', 'AMZN', 'TSLA', 'META', 'SPY'];
const HORIZONS = [1, 3, 5, 7, 14, 30];

/** Ticker + horizon + model form that opens the forecast on the stock page. */
const SearchBar: React.FC = () => {
  const { prefs } = usePreferences();
  const openStock = useStockOpen();
  const [ticker, setTicker] = useState(() => localStorage.getItem('lastTicker') || '');
  const [horizon, setHorizon] = useState(prefs.default_horizon);
  const [model, setModel] = useState<ModelName>(prefs.default_model);
  const valid = validateTicker(ticker);

  const go = (symbol: string) => {
    const s = symbol.trim().toUpperCase();
    if (!validateTicker(s)) return;
    localStorage.setItem('lastTicker', s);
    openStock(s, { search: `horizon=${horizon}&model=${model}`, hash: 'forecast' });
  };

  return (
    <div>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          go(ticker);
        }}
        className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 mb-4"
      >
        <div>
          <label htmlFor="qp-ticker" className="label">Ticker</label>
          <input id="qp-ticker" value={ticker} onChange={(e) => setTicker(e.target.value.toUpperCase())} placeholder="e.g. AAPL" className="input-field" maxLength={12} />
        </div>
        <div>
          <label htmlFor="qp-horizon" className="label">Horizon</label>
          <select id="qp-horizon" value={horizon} onChange={(e) => setHorizon(Number(e.target.value))} className="input-field">
            {HORIZONS.map((h) => (
              <option key={h} value={h}>{h} trading day{h > 1 ? 's' : ''}</option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="qp-model" className="label">AI model</label>
          <select id="qp-model" value={model} onChange={(e) => setModel(e.target.value as ModelName)} className="input-field">
            {(Object.keys(MODEL_LABELS) as ModelName[]).map((m) => (
              <option key={m} value={m}>{MODEL_LABELS[m]}</option>
            ))}
          </select>
        </div>
        <div className="flex items-end">
          <button type="submit" disabled={!valid} className="btn-primary w-full">Predict</button>
        </div>
      </form>
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-xs text-muted mr-1">Popular:</span>
        {POPULAR_TICKERS.map((t) => (
          <button key={t} onClick={() => go(t)} className="chip px-2.5 py-1 text-xs">{t}</button>
        ))}
      </div>
    </div>
  );
};

export default SearchBar;
