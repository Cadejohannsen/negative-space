import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { errorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';

/** Star toggle that adds or removes a ticker from the user's watchlist. */
const WatchButton: React.FC<{ ticker: string; compact?: boolean }> = ({ ticker, compact }) => {
  const { user, isWatched, addToWatchlist, removeFromWatchlist } = useAuth();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const watched = isWatched(ticker);

  const toggle = async () => {
    if (!user) {
      navigate('/login', { state: { from: `/stock/${ticker}` } });
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await (watched ? removeFromWatchlist(ticker) : addToWatchlist(ticker));
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  };

  const label = watched ? 'Remove from watchlist' : 'Add to watchlist';
  return (
    <span className="inline-flex items-center gap-2">
      <button
        onClick={toggle}
        disabled={busy}
        className={compact ? 'p-1.5 rounded-btn hover:bg-line/10' : watched ? 'btn-secondary' : 'btn-primary'}
        aria-label={label}
        aria-pressed={watched}
        title={user ? label : 'Log in to use a watchlist'}
      >
        <span className={watched ? 'text-accent' : compact ? 'text-muted' : ''} aria-hidden>
          {watched ? '★' : '☆'}
        </span>
        {!compact && (watched ? 'Watching' : 'Watch')}
      </button>
      {error && <span className="text-xs text-down">{error}</span>}
    </span>
  );
};

export default WatchButton;
