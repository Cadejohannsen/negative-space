import type { ModelName, Preferences, WidgetId } from '../types';

export const DEFAULT_PREFERENCES: Preferences = {
  theme: 'dark',
  accent: '#c4622d',
  font: 'poppins',
  density: 'comfortable',
  radius: 'rounded',
  background: 'space',
  animations: true,
  chart_type: 'area',
  color_scheme: 'green-red',
  indicators: { sma: false, ema: false, bollinger: false, volume: true },
  default_range: '6mo',
  default_model: 'random_forest',
  default_horizon: 7,
  refresh_seconds: 60,
  stock_open_mode: 'same-tab',
  dashboard_widgets: [
    { id: 'market', visible: true },
    { id: 'picks', visible: true },
    { id: 'watchlist', visible: true },
    { id: 'quickPredict', visible: true },
  ],
};

export const WIDGET_LABELS: Record<WidgetId, { title: string; description: string }> = {
  market: { title: 'Market overview', description: 'Live S&P 500, Dow, Nasdaq, Russell 2000 and VIX' },
  picks: { title: "Today's AI picks", description: 'Strongest bullish and bearish daily forecasts' },
  watchlist: { title: 'Watchlist', description: 'Your saved symbols with live prices and AI signals' },
  quickPredict: { title: 'Quick predict', description: 'Jump straight to a forecast for any ticker' },
};

export const MODEL_LABELS: Record<ModelName, string> = {
  ridge: 'Ridge Regression',
  random_forest: 'Random Forest',
  gradient_boosting: 'Gradient Boosting',
  ensemble: 'Ensemble (all three)',
};

export const ACCENT_PRESETS = [
  { name: 'Copper', value: '#c4622d' },
  { name: 'Crimson', value: '#dc2626' },
  { name: 'Amber', value: '#d97706' },
  { name: 'Emerald', value: '#059669' },
  { name: 'Teal', value: '#0d9488' },
  { name: 'Sky', value: '#0284c7' },
  { name: 'Indigo', value: '#4f46e5' },
  { name: 'Violet', value: '#7c3aed' },
  { name: 'Pink', value: '#db2777' },
  { name: 'Slate', value: '#64748b' },
];

const FONTS: Record<Preferences['font'], { body: string; head: string; headUpper: boolean }> = {
  poppins: { body: "'Poppins', sans-serif", head: "'Bebas Neue', sans-serif", headUpper: true },
  inter: { body: "'Inter', sans-serif", head: "'Inter', sans-serif", headUpper: false },
  system: { body: 'system-ui, -apple-system, Segoe UI, Roboto, sans-serif', head: 'system-ui, -apple-system, Segoe UI, Roboto, sans-serif', headUpper: false },
  mono: { body: "'JetBrains Mono', ui-monospace, monospace", head: "'JetBrains Mono', ui-monospace, monospace", headUpper: false },
};

const RADIUS: Record<Preferences['radius'], { card: string; btn: string }> = {
  sharp: { card: '2px', btn: '2px' },
  rounded: { card: '12px', btn: '10px' },
  round: { card: '22px', btn: '999px' },
};

function hexToRgb(hex: string): [number, number, number] {
  const n = parseInt(hex.replace('#', ''), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

const triplet = (hex: string) => hexToRgb(hex).join(' ');

function luminance(hex: string): number {
  const [r, g, b] = hexToRgb(hex).map((v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function isValidHex(value: string): boolean {
  return /^#[0-9a-fA-F]{6}$/.test(value);
}

export function resolveMode(theme: Preferences['theme']): 'dark' | 'light' {
  if (theme !== 'system') return theme;
  return window.matchMedia?.('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
}

export interface ThemeColors {
  mode: 'dark' | 'light';
  accent: string;
  up: string;
  down: string;
  fg: string;
  muted: string;
  grid: string;
  surface: string;
  forecast: string;
}

const PALETTE = {
  dark: { bg: '#0d0b0b', surface: '#17120f', surface2: '#241c18', fg: '#f7f5f4', muted: '#a8a29e', line: '#ffffff' },
  light: { bg: '#f4f2ef', surface: '#ffffff', surface2: '#efebe7', fg: '#1c1917', muted: '#57534e', line: '#1c1917' },
};

const UP_DOWN = {
  'green-red': { dark: ['#22c55e', '#ef4444'], light: ['#15803d', '#dc2626'] },
  'blue-orange': { dark: ['#60a5fa', '#fb923c'], light: ['#1d4ed8', '#c2410c'] },
  mono: { dark: ['#f5f5f4', '#78716c'], light: ['#1c1917', '#a8a29e'] },
} as const;

export function themeColors(prefs: Preferences): ThemeColors {
  const mode = resolveMode(prefs.theme);
  const p = PALETTE[mode];
  const [up, down] = UP_DOWN[prefs.color_scheme][mode];
  return {
    mode,
    accent: prefs.accent,
    up,
    down,
    fg: p.fg,
    muted: p.muted,
    grid: mode === 'dark' ? 'rgba(255,255,255,0.08)' : 'rgba(0,0,0,0.08)',
    surface: p.surface,
    forecast: mode === 'dark' ? '#f5f5f4' : '#1c1917',
  };
}

/** Write every preference into CSS variables on <html> so Tailwind classes pick them up. */
export function applyTheme(prefs: Preferences): void {
  const root = document.documentElement;
  const colors = themeColors(prefs);
  const p = PALETTE[colors.mode];
  const font = FONTS[prefs.font];
  const radius = RADIUS[prefs.radius];
  const vars: Record<string, string> = {
    '--c-bg': triplet(p.bg),
    '--c-surface': triplet(p.surface),
    '--c-surface-2': triplet(p.surface2),
    '--c-fg': triplet(p.fg),
    '--c-muted': triplet(p.muted),
    '--c-line': triplet(p.line),
    '--c-accent': triplet(prefs.accent),
    '--c-accent-fg': luminance(prefs.accent) > 0.45 ? '17 17 17' : '255 255 255',
    '--c-up': triplet(colors.up),
    '--c-down': triplet(colors.down),
    '--font-body': font.body,
    '--font-head': font.head,
    '--head-transform': font.headUpper ? 'uppercase' : 'none',
    '--head-spacing': font.headUpper ? '0.04em' : '-0.01em',
    '--head-weight': font.headUpper ? '400' : '700',
    '--radius-card': radius.card,
    '--radius-btn': radius.btn,
    '--pad': prefs.density === 'compact' ? '0.9rem' : '1.5rem',
    '--gap': prefs.density === 'compact' ? '0.75rem' : '1.5rem',
  };
  for (const [k, v] of Object.entries(vars)) root.style.setProperty(k, v);
  root.classList.toggle('dark', colors.mode === 'dark');
  root.classList.toggle('light', colors.mode === 'light');
  root.classList.toggle('no-anim', !prefs.animations);
  root.style.colorScheme = colors.mode;
}

/** Fill any missing keys from defaults, e.g. when stored preferences predate a new option. */
export function normalizePreferences(raw: Partial<Preferences> | null | undefined): Preferences {
  const merged: Preferences = {
    ...DEFAULT_PREFERENCES,
    ...(raw ?? {}),
    indicators: { ...DEFAULT_PREFERENCES.indicators, ...(raw?.indicators ?? {}) },
  };
  if (!isValidHex(merged.accent)) merged.accent = DEFAULT_PREFERENCES.accent;
  const seen = new Set<WidgetId>();
  const widgets = (raw?.dashboard_widgets ?? []).filter((w) => {
    if (!w || !(w.id in WIDGET_LABELS) || seen.has(w.id)) return false;
    seen.add(w.id);
    return true;
  });
  for (const w of DEFAULT_PREFERENCES.dashboard_widgets) if (!seen.has(w.id)) widgets.push({ ...w });
  merged.dashboard_widgets = widgets;
  return merged;
}
