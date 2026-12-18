import { useEffect, useRef } from 'react';

/**
 * Call `fn` immediately and then every `seconds` while the tab is visible.
 * A value of 0 disables repeat polling (the first call still happens).
 */
export function usePolling(fn: () => void | Promise<void>, seconds: number, deps: unknown[] = []): void {
  const saved = useRef(fn);
  saved.current = fn;

  useEffect(() => {
    saved.current();
    if (!seconds) return;
    const id = window.setInterval(() => {
      if (document.visibilityState === 'visible') saved.current();
    }, seconds * 1000);
    const onVisible = () => {
      if (document.visibilityState === 'visible') saved.current();
    };
    document.addEventListener('visibilitychange', onVisible);
    return () => {
      window.clearInterval(id);
      document.removeEventListener('visibilitychange', onVisible);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [seconds, ...deps]);
}
