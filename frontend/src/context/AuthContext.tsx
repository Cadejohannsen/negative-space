import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { apiClient } from '../api/client';
import { forgetIntro } from '../lib/intro';
import type { Preferences, User } from '../types';

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (email: string, password: string, displayName: string, preferences?: Preferences) => Promise<User>;
  logout: () => Promise<void>;
  setUser: (user: User | null) => void;
  watchlist: string[];
  isWatched: (ticker: string) => boolean;
  addToWatchlist: (ticker: string) => Promise<void>;
  removeFromWatchlist: (ticker: string) => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [watchlist, setWatchlist] = useState<string[]>([]);

  useEffect(() => {
    apiClient
      .me()
      .then(setUser)
      .catch(() => setUser(null))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!user) {
      setWatchlist([]);
      return;
    }
    apiClient.getWatchlist().then(setWatchlist).catch(() => setWatchlist([]));
  }, [user?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  const login = useCallback(async (email: string, password: string) => {
    const u = await apiClient.login(email, password);
    setUser(u);
    return u;
  }, []);

  const register = useCallback(async (email: string, password: string, displayName: string, preferences?: Preferences) => {
    const u = await apiClient.register(email, password, displayName, preferences);
    setUser(u);
    return u;
  }, []);

  const logout = useCallback(async () => {
    try {
      await apiClient.logout();
    } finally {
      setUser(null);
      // Play the welcome intro again for whoever uses the app next.
      forgetIntro();
    }
  }, []);

  const addToWatchlist = useCallback(async (ticker: string) => {
    setWatchlist(await apiClient.addToWatchlist(ticker));
  }, []);

  const removeFromWatchlist = useCallback(async (ticker: string) => {
    setWatchlist(await apiClient.removeFromWatchlist(ticker));
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      loading,
      login,
      register,
      logout,
      setUser,
      watchlist,
      isWatched: (t: string) => watchlist.includes(t.toUpperCase()),
      addToWatchlist,
      removeFromWatchlist,
    }),
    [user, loading, login, register, logout, watchlist, addToWatchlist, removeFromWatchlist],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>');
  return ctx;
}
