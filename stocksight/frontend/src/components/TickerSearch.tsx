import React, { useEffect, useId, useRef, useState } from 'react';
import { apiClient } from '../api/client';
import { useStockOpen } from '../hooks';
import { validateTicker } from '../lib/format';
import type { SearchResult } from '../types';

interface TickerSearchProps {
  placeholder?: string;
  className?: string;
  /** Called with the chosen symbol. Defaults to opening the stock page. */
  onSelect?: (symbol: string) => void;
  autoFocus?: boolean;
}

/** Search box with live Yahoo Finance suggestions and keyboard navigation. */
const TickerSearch: React.FC<TickerSearchProps> = ({ placeholder = 'Search stocks, ETFs, indices...', className = '', onSelect, autoFocus }) => {
  const openStock = useStockOpen();
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<SearchResult[]>([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const [loading, setLoading] = useState(false);
  const boxRef = useRef<HTMLDivElement>(null);
  const listId = useId();

  useEffect(() => {
    const q = query.trim();
    if (q.length < 1) {
      setResults([]);
      return;
    }
    let cancelled = false;
    setLoading(true);
    const t = window.setTimeout(() => {
      apiClient
        .search(q)
        .then((r) => !cancelled && setResults(r))
        .catch(() => !cancelled && setResults([]))
        .finally(() => !cancelled && setLoading(false));
    }, 250);
    return () => {
      cancelled = true;
      window.clearTimeout(t);
    };
  }, [query]);

  useEffect(() => {
    const onClick = (e: MouseEvent) => {
      if (boxRef.current && !boxRef.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener('mousedown', onClick);
    return () => document.removeEventListener('mousedown', onClick);
  }, []);

  const choose = (symbol: string) => {
    const s = symbol.toUpperCase();
    setQuery('');
    setResults([]);
    setOpen(false);
    setActive(-1);
    if (onSelect) onSelect(s);
    else openStock(s);
  };

  const onKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setOpen(true);
      setActive((a) => Math.min(a + 1, results.length - 1));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setActive((a) => Math.max(a - 1, -1));
    } else if (e.key === 'Enter') {
      e.preventDefault();
      if (active >= 0 && results[active]) choose(results[active].symbol);
      else if (results.length && results[0].symbol.toUpperCase() === query.trim().toUpperCase()) choose(results[0].symbol);
      else if (validateTicker(query)) choose(query.trim());
    } else if (e.key === 'Escape') {
      setOpen(false);
    }
  };

  const showList = open && query.trim().length > 0;

  return (
    <div ref={boxRef} className={`relative ${className}`}>
      <svg className="w-4 h-4 text-muted absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden>
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-4.35-4.35M11 18a7 7 0 100-14 7 7 0 000 14z" />
      </svg>
      <input
        type="text"
        value={query}
        autoFocus={autoFocus}
        onChange={(e) => {
          setQuery(e.target.value);
          setOpen(true);
          setActive(-1);
        }}
        onFocus={() => setOpen(true)}
        onKeyDown={onKeyDown}
        placeholder={placeholder}
        className="input-field pl-9 py-2 text-sm"
        role="combobox"
        aria-expanded={showList}
        aria-controls={listId}
        aria-autocomplete="list"
        aria-label="Search for a stock"
      />
      {showList && (
        <ul id={listId} role="listbox" className="absolute z-50 mt-1 w-full min-w-[18rem] bg-surface border border-line/15 rounded-card shadow-xl overflow-hidden">
          {loading && results.length === 0 && <li className="px-4 py-3 text-sm text-muted">Searching...</li>}
          {!loading && results.length === 0 && (
            <li className="px-4 py-3 text-sm text-muted">
              {validateTicker(query) ? (
                <button className="text-left w-full" onClick={() => choose(query.trim())}>
                  Open <span className="font-semibold text-fg">{query.trim().toUpperCase()}</span>
                </button>
              ) : (
                'No matches'
              )}
            </li>
          )}
          {results.map((r, i) => (
            <li key={r.symbol} role="option" aria-selected={i === active}>
              <button
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => choose(r.symbol)}
                onMouseEnter={() => setActive(i)}
                className={`w-full text-left px-4 py-2.5 flex items-center justify-between gap-3 ${i === active ? 'bg-accent/15' : ''}`}
              >
                <span className="min-w-0">
                  <span className="font-semibold text-fg text-sm">{r.symbol}</span>
                  <span className="block text-xs text-muted truncate">{r.name}</span>
                </span>
                <span className="text-[10px] uppercase tracking-wide text-muted flex-shrink-0">
                  {[r.type, r.exchange].filter(Boolean).join(' · ')}
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
};

export default TickerSearch;
