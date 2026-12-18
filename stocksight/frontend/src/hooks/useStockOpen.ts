import { useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { usePreferences } from '../context/PreferencesContext';

export function useStockOpen() {
  const navigate = useNavigate();
  const { prefs } = usePreferences();

  return useCallback(
    (ticker: string, options?: { search?: string; hash?: string }) => {
      const encoded = encodeURIComponent(ticker.toUpperCase());
      const qs = options?.search ? `?${options.search}` : '';
      const frag = options?.hash ? `#${options.hash}` : '';
      const path = `/stock/${encoded}${qs}${frag}`;
      if (prefs.stock_open_mode === 'new-tab') {
        window.open(path, '_blank', 'noopener,noreferrer');
      } else {
        navigate(path);
      }
    },
    [navigate, prefs.stock_open_mode],
  );
}
