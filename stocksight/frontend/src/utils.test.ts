import { describe, expect, it } from 'vitest';
import { formatAxisDate, formatCurrency, formatPercent, formatReturn, validateTicker } from './lib/format';
import { DEFAULT_PREFERENCES, isValidHex, normalizePreferences, themeColors } from './lib/theme';

describe('format helpers', () => {
  it('formats currency', () => {
    expect(formatCurrency(123.45)).toBe('$123.45');
    expect(formatCurrency(1000)).toBe('$1,000.00');
    expect(formatCurrency(null)).toBe('—');
  });

  it('formats signed percentages and returns', () => {
    expect(formatPercent(12.345)).toBe('+12.35%');
    expect(formatPercent(-5.678)).toBe('-5.68%');
    expect(formatReturn(0.015)).toBe('+1.50%');
  });

  it('validates tickers including indices and share classes', () => {
    expect(validateTicker('AAPL')).toBe(true);
    expect(validateTicker('brk-b')).toBe(true);
    expect(validateTicker('BRK.B')).toBe(true);
    expect(validateTicker('^GSPC')).toBe(true);
    expect(validateTicker('INVALID@')).toBe(false);
    expect(validateTicker('')).toBe(false);
  });

  it('formats axis dates for daily and intraday data', () => {
    expect(formatAxisDate('2026-10-30')).toBe('Oct 30');
    expect(formatAxisDate('2026-10-30 13:45')).toBe('13:45');
  });
});

describe('preferences', () => {
  it('fills missing keys and widgets from defaults', () => {
    const p = normalizePreferences({ theme: 'light', dashboard_widgets: [{ id: 'watchlist', visible: false }] });
    expect(p.theme).toBe('light');
    expect(p.font).toBe(DEFAULT_PREFERENCES.font);
    expect(p.dashboard_widgets.map((w) => w.id)).toEqual(['watchlist', 'market', 'picks', 'quickPredict']);
    expect(p.dashboard_widgets[0].visible).toBe(false);
  });

  it('rejects invalid accent colours', () => {
    expect(isValidHex('#c4622d')).toBe(true);
    expect(isValidHex('red')).toBe(false);
    expect(normalizePreferences({ accent: 'red' }).accent).toBe(DEFAULT_PREFERENCES.accent);
  });

  it('switches gain/loss colours for colour-blind mode', () => {
    const normal = themeColors({ ...DEFAULT_PREFERENCES, theme: 'dark' });
    const cb = themeColors({ ...DEFAULT_PREFERENCES, theme: 'dark', color_scheme: 'blue-orange' });
    expect(normal.up).not.toBe(cb.up);
    expect(cb.mode).toBe('dark');
  });
});
