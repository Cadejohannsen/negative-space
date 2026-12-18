import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import { apiClient } from '../api/client';
import { applyTheme, DEFAULT_PREFERENCES, normalizePreferences, themeColors, type ThemeColors } from '../lib/theme';
import type { Preferences } from '../types';
import { useAuth } from './AuthContext';

const STORAGE_KEY = 'marketmag:preferences';

type SaveState = 'idle' | 'saving' | 'saved' | 'error';

interface PreferencesContextValue {
  prefs: Preferences;
  colors: ThemeColors;
  update: (patch: Partial<Preferences>) => void;
  reset: () => void;
  saveState: SaveState;
  synced: boolean;
}

const PreferencesContext = createContext<PreferencesContextValue | null>(null);

function loadLocal(): Preferences {
  try {
    return normalizePreferences(JSON.parse(localStorage.getItem(STORAGE_KEY) || 'null'));
  } catch {
    return DEFAULT_PREFERENCES;
  }
}

export const PreferencesProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user } = useAuth();
  const [prefs, setPrefs] = useState<Preferences>(loadLocal);
  const [saveState, setSaveState] = useState<SaveState>('idle');
  const [systemTick, setSystemTick] = useState(0);
  const saveTimer = useRef<number | undefined>(undefined);
  const userId = user?.id;

  // Apply theme whenever preferences (or the OS colour scheme) change.
  useEffect(() => {
    applyTheme(prefs);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(prefs));
  }, [prefs, systemTick]);

  useEffect(() => {
    const mq = window.matchMedia?.('(prefers-color-scheme: light)');
    if (!mq) return;
    const onChange = () => setSystemTick((t) => t + 1);
    mq.addEventListener('change', onChange);
    return () => mq.removeEventListener('change', onChange);
  }, []);

  // After login, the account's saved preferences replace the local ones.
  useEffect(() => {
    if (!userId) return;
    let cancelled = false;
    apiClient
      .getPreferences()
      .then((server) => {
        if (!cancelled) setPrefs(normalizePreferences(server));
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, [userId]);

  const persist = useCallback(
    (next: Preferences) => {
      if (!userId) return;
      window.clearTimeout(saveTimer.current);
      setSaveState('saving');
      saveTimer.current = window.setTimeout(() => {
        apiClient
          .savePreferences(next)
          .then(() => setSaveState('saved'))
          .catch(() => setSaveState('error'));
      }, 500);
    },
    [userId],
  );

  const update = useCallback(
    (patch: Partial<Preferences>) => {
      setPrefs((prev) => {
        const next = normalizePreferences({ ...prev, ...patch });
        persist(next);
        return next;
      });
    },
    [persist],
  );

  const reset = useCallback(() => {
    const next = normalizePreferences(DEFAULT_PREFERENCES);
    setPrefs(next);
    persist(next);
  }, [persist]);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  const colors = useMemo(() => themeColors(prefs), [prefs, systemTick]);

  const value = useMemo(
    () => ({ prefs, colors, update, reset, saveState, synced: Boolean(userId) }),
    [prefs, colors, update, reset, saveState, userId],
  );

  return <PreferencesContext.Provider value={value}>{children}</PreferencesContext.Provider>;
};

export function usePreferences(): PreferencesContextValue {
  const ctx = useContext(PreferencesContext);
  if (!ctx) throw new Error('usePreferences must be used inside <PreferencesProvider>');
  return ctx;
}
