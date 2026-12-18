import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { apiClient, errorMessage } from '../api/client';
import ChangeText from '../components/ChangeText';
import ErrorMessage from '../components/ErrorMessage';
import { PageContainer, PageTitle } from '../components/Layout';
import SignalBadge from '../components/SignalBadge';
import Sparkline from '../components/Sparkline';
import { useAuth } from '../context/AuthContext';
import { usePreferences } from '../context/PreferencesContext';
import { forgetIntro } from '../lib/intro';
import { ACCENT_PRESETS, isValidHex, MODEL_LABELS, WIDGET_LABELS } from '../lib/theme';
import type { ChartRange, ModelName, Preferences } from '../types';
import { StrengthMeter } from './Register';

type Tab = 'appearance' | 'dashboard' | 'defaults' | 'account';
const TABS: { id: Tab; label: string }[] = [
  { id: 'appearance', label: 'Appearance' },
  { id: 'dashboard', label: 'Dashboard' },
  { id: 'defaults', label: 'Data & AI' },
  { id: 'account', label: 'Account' },
];

// ------------------------------------------------------------------ small controls
function Segmented<T extends string | number>({ label, value, options, onChange }: {
  label: string;
  value: T;
  options: { value: T; label: string }[];
  onChange: (v: T) => void;
}) {
  return (
    <fieldset>
      <legend className="label">{label}</legend>
      <div className="flex flex-wrap gap-1.5">
        {options.map((o) => (
          <button key={String(o.value)} type="button" onClick={() => onChange(o.value)} className={`chip ${value === o.value ? 'chip-active' : ''}`} aria-pressed={value === o.value}>
            {o.label}
          </button>
        ))}
      </div>
    </fieldset>
  );
}

/** Clears the "already seen" flag and plays the scroll intro again. */
const ReplayIntro: React.FC = () => {
  const navigate = useNavigate();
  return (
    <div className="flex items-center justify-between gap-4 py-1">
      <span>
        <span className="text-sm text-fg">Welcome intro</span>
        <span className="block text-xs text-muted">The scrolling tour shown on your first visit.</span>
      </span>
      <button
        type="button"
        onClick={() => {
          forgetIntro();
          navigate('/intro');
        }}
        className="btn-secondary flex-shrink-0"
      >
        Watch again
      </button>
    </div>
  );
};

const Toggle: React.FC<{ label: string; description?: string; checked: boolean; onChange: (v: boolean) => void }> = ({ label, description, checked, onChange }) => (
  <label className="flex items-center justify-between gap-4 cursor-pointer py-1">
    <span>
      <span className="text-sm text-fg">{label}</span>
      {description && <span className="block text-xs text-muted">{description}</span>}
    </span>
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      onClick={() => onChange(!checked)}
      className={`relative w-11 h-6 rounded-full transition-colors flex-shrink-0 ${checked ? 'bg-accent' : 'bg-line/20'}`}
    >
      <span className={`absolute top-0.5 left-0.5 w-5 h-5 rounded-full bg-white shadow transition-transform ${checked ? 'translate-x-5' : ''}`} />
    </button>
  </label>
);

const Section: React.FC<{ title: string; description?: string; children: React.ReactNode }> = ({ title, description, children }) => (
  <section className="panel-card space-y-5">
    <div>
      <h2 className="font-semibold text-lg">{title}</h2>
      {description && <p className="text-sm text-muted">{description}</p>}
    </div>
    {children}
  </section>
);

// ------------------------------------------------------------------ appearance
const LivePreview: React.FC = () => (
  <div className="panel-card sticky top-24">
    <p className="text-xs uppercase tracking-wider text-muted mb-3">Live preview</p>
    <h3 className="font-head text-3xl leading-none mb-1">AAPL</h3>
    <p className="text-sm text-muted mb-3">Apple Inc.</p>
    <div className="flex items-baseline gap-2 mb-3">
      <span className="text-2xl font-semibold tabular-nums">$346.48</span>
      <ChangeText change={-5.57} percent={-1.58} />
    </div>
    <div className="mb-4">
      <Sparkline values={[338, 341, 339, 344, 347, 345, 349, 352, 350, 346]} width={240} height={56} />
    </div>
    <div className="flex flex-wrap gap-2 mb-4">
      <SignalBadge signal="Bullish" />
      <SignalBadge signal="Bearish" />
      <SignalBadge signal="Neutral" />
    </div>
    <div className="flex gap-2">
      <button className="btn-primary flex-1" type="button">Primary</button>
      <button className="btn-secondary flex-1" type="button">Secondary</button>
    </div>
  </div>
);

const AppearanceTab: React.FC<{ prefs: Preferences; update: (p: Partial<Preferences>) => void }> = ({ prefs, update }) => {
  const [hex, setHex] = useState(prefs.accent);
  useEffect(() => setHex(prefs.accent), [prefs.accent]);

  return (
    <div className="grid lg:grid-cols-[1fr_320px] gap-card items-start">
      <div className="space-y-gap">
        <Section title="Theme" description="Colour mode, accent and the colours used for gains and losses.">
          <Segmented label="Mode" value={prefs.theme} onChange={(theme) => update({ theme })} options={[
            { value: 'dark', label: 'Dark' }, { value: 'light', label: 'Light' }, { value: 'system', label: 'Match system' },
          ]} />
          <fieldset>
            <legend className="label">Accent colour</legend>
            <div className="flex flex-wrap items-center gap-2">
              {ACCENT_PRESETS.map((c) => (
                <button
                  key={c.value}
                  type="button"
                  onClick={() => update({ accent: c.value })}
                  className={`w-8 h-8 rounded-full border-2 transition-transform hover:scale-110 ${prefs.accent === c.value ? 'border-fg scale-110' : 'border-transparent'}`}
                  style={{ backgroundColor: c.value }}
                  aria-label={c.name}
                  aria-pressed={prefs.accent === c.value}
                  title={c.name}
                />
              ))}
              <label className="flex items-center gap-2 ml-2">
                <input type="color" value={prefs.accent} onChange={(e) => update({ accent: e.target.value })} className="w-8 h-8 rounded cursor-pointer bg-transparent" aria-label="Custom accent colour" />
                <input
                  value={hex}
                  onChange={(e) => {
                    setHex(e.target.value);
                    if (isValidHex(e.target.value)) update({ accent: e.target.value.toLowerCase() });
                  }}
                  className="input-field w-28 py-1.5 text-sm font-mono"
                  aria-label="Accent hex code"
                  maxLength={7}
                />
              </label>
            </div>
          </fieldset>
          <Segmented label="Gain / loss colours" value={prefs.color_scheme} onChange={(color_scheme) => update({ color_scheme })} options={[
            { value: 'green-red', label: 'Green / Red' }, { value: 'blue-orange', label: 'Blue / Orange (colour-blind friendly)' }, { value: 'mono', label: 'Monochrome' },
          ]} />
        </Section>

        <Section title="Layout & type">
          <Segmented label="Font" value={prefs.font} onChange={(font) => update({ font })} options={[
            { value: 'poppins', label: 'Poppins + Bebas' }, { value: 'inter', label: 'Inter' }, { value: 'system', label: 'System' }, { value: 'mono', label: 'Monospace' },
          ]} />
          <Segmented label="Density" value={prefs.density} onChange={(density) => update({ density })} options={[
            { value: 'comfortable', label: 'Comfortable' }, { value: 'compact', label: 'Compact' },
          ]} />
          <Segmented label="Corners" value={prefs.radius} onChange={(radius) => update({ radius })} options={[
            { value: 'sharp', label: 'Sharp' }, { value: 'rounded', label: 'Rounded' }, { value: 'round', label: 'Extra round' },
          ]} />
          <Segmented label="Background" value={prefs.background} onChange={(background) => update({ background })} options={[
            { value: 'space', label: 'Earth from space' }, { value: 'gradient', label: 'Accent gradient' }, { value: 'solid', label: 'Solid' },
          ]} />
          <Toggle label="Animations" description="Scroll reveals, chart animations and transitions." checked={prefs.animations} onChange={(animations) => update({ animations })} />
          <ReplayIntro />
        </Section>

        <Section title="Charts">
          <Segmented label="Price chart style" value={prefs.chart_type} onChange={(chart_type) => update({ chart_type })} options={[
            { value: 'area', label: 'Area' }, { value: 'line', label: 'Line' },
          ]} />
          <div>
            <p className="label">Indicators shown by default</p>
            <div className="space-y-1">
              <Toggle label="Simple moving averages (20 and 50 day)" checked={prefs.indicators.sma} onChange={(sma) => update({ indicators: { ...prefs.indicators, sma } })} />
              <Toggle label="Exponential moving averages (12 and 26 day)" checked={prefs.indicators.ema} onChange={(ema) => update({ indicators: { ...prefs.indicators, ema } })} />
              <Toggle label="Bollinger bands" checked={prefs.indicators.bollinger} onChange={(bollinger) => update({ indicators: { ...prefs.indicators, bollinger } })} />
              <Toggle label="Volume bars" checked={prefs.indicators.volume} onChange={(volume) => update({ indicators: { ...prefs.indicators, volume } })} />
            </div>
          </div>
        </Section>
      </div>
      <LivePreview />
    </div>
  );
};

// ------------------------------------------------------------------ dashboard layout
const DashboardTab: React.FC<{ prefs: Preferences; update: (p: Partial<Preferences>) => void }> = ({ prefs, update }) => {
  const widgets = prefs.dashboard_widgets;
  const move = (index: number, delta: number) => {
    const next = [...widgets];
    const target = index + delta;
    if (target < 0 || target >= next.length) return;
    [next[index], next[target]] = [next[target], next[index]];
    update({ dashboard_widgets: next });
  };
  const toggle = (index: number) =>
    update({ dashboard_widgets: widgets.map((w, i) => (i === index ? { ...w, visible: !w.visible } : w)) });

  return (
    <Section title="Dashboard widgets" description="Choose which sections appear on your dashboard and in what order.">
      <ul className="space-y-2">
        {widgets.map((w, i) => (
          <li key={w.id} className={`panel-flat p-4 flex items-center gap-4 ${w.visible ? '' : 'opacity-60'}`}>
            <div className="flex flex-col gap-1">
              <button type="button" onClick={() => move(i, -1)} disabled={i === 0} className="btn-ghost px-2 py-0.5 text-xs" aria-label={`Move ${WIDGET_LABELS[w.id].title} up`}>▲</button>
              <button type="button" onClick={() => move(i, 1)} disabled={i === widgets.length - 1} className="btn-ghost px-2 py-0.5 text-xs" aria-label={`Move ${WIDGET_LABELS[w.id].title} down`}>▼</button>
            </div>
            <div className="flex-1 min-w-0">
              <p className="font-medium">{WIDGET_LABELS[w.id].title}</p>
              <p className="text-xs text-muted">{WIDGET_LABELS[w.id].description}</p>
            </div>
            <Toggle label={w.visible ? 'Shown' : 'Hidden'} checked={w.visible} onChange={() => toggle(i)} />
          </li>
        ))}
      </ul>
      <Link to="/dashboard" className="btn-secondary">View dashboard</Link>
    </Section>
  );
};

// ------------------------------------------------------------------ data & AI defaults
const DefaultsTab: React.FC<{ prefs: Preferences; update: (p: Partial<Preferences>) => void }> = ({ prefs, update }) => (
  <div className="space-y-gap">
    <Section title="Navigation" description="Controls how stock pages open when you click a ticker.">
      <Segmented label="Open stocks in" value={prefs.stock_open_mode} onChange={(stock_open_mode) => update({ stock_open_mode })} options={[
        { value: 'same-tab', label: 'Same tab' }, { value: 'new-tab', label: 'New tab' },
      ]} />
    </Section>
    <Section title="Live data" description="Prices come from Yahoo Finance. Faster refresh means more up-to-date numbers while the market is open.">
      <Segmented label="Auto-refresh prices" value={prefs.refresh_seconds} onChange={(refresh_seconds) => update({ refresh_seconds })} options={[
        { value: 30, label: 'Every 30 s' }, { value: 60, label: 'Every minute' }, { value: 300, label: 'Every 5 min' }, { value: 0, label: 'Off' },
      ]} />
      <Segmented<ChartRange> label="Default chart range" value={prefs.default_range} onChange={(default_range) => update({ default_range })} options={[
        { value: '1d', label: '1D' }, { value: '5d', label: '5D' }, { value: '1mo', label: '1M' }, { value: '6mo', label: '6M' }, { value: 'ytd', label: 'YTD' }, { value: '1y', label: '1Y' }, { value: '5y', label: '5Y' },
      ]} />
    </Section>
    <Section title="AI forecasts" description="Used when you open a stock or use Quick predict.">
      <div className="grid sm:grid-cols-2 gap-4">
        <div>
          <label htmlFor="d-model" className="label">Default model</label>
          <select id="d-model" value={prefs.default_model} onChange={(e) => update({ default_model: e.target.value as ModelName })} className="input-field">
            {(Object.keys(MODEL_LABELS) as ModelName[]).map((m) => (
              <option key={m} value={m}>{MODEL_LABELS[m]}</option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="d-horizon" className="label">Default horizon: {prefs.default_horizon} trading day{prefs.default_horizon > 1 ? 's' : ''}</label>
          <input id="d-horizon" type="range" min={1} max={30} value={prefs.default_horizon} onChange={(e) => update({ default_horizon: Number(e.target.value) })} className="w-full accent-[rgb(var(--c-accent))]" />
        </div>
      </div>
    </Section>
  </div>
);

// ------------------------------------------------------------------ account
const AccountTab: React.FC = () => {
  const { user, setUser, logout } = useAuth();
  const navigate = useNavigate();
  const [name, setName] = useState(user?.display_name ?? '');
  const [email, setEmail] = useState(user?.email ?? '');
  const [emailPassword, setEmailPassword] = useState('');
  const [profileMsg, setProfileMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [current, setCurrent] = useState('');
  const [next, setNext] = useState('');
  const [confirm, setConfirm] = useState('');
  const [pwMsg, setPwMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [deletePw, setDeletePw] = useState('');
  const [deleteConfirm, setDeleteConfirm] = useState('');
  const [deleteError, setDeleteError] = useState<string | null>(null);

  if (!user) {
    return (
      <Section title="Account">
        <p className="text-muted">Your appearance settings are saved in this browser. Log in or create an account to sync them, keep a watchlist and access your dashboard anywhere.</p>
        <div className="flex gap-2">
          <Link to="/login" state={{ from: '/settings' }} className="btn-secondary">Log in</Link>
          <Link to="/register" state={{ from: '/settings' }} className="btn-primary">Create account</Link>
        </div>
      </Section>
    );
  }

  const emailChanged = email.trim().toLowerCase() !== user.email;

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setProfileMsg(null);
    try {
      const u = await apiClient.updateProfile({
        display_name: name,
        ...(emailChanged ? { email, current_password: emailPassword } : {}),
      });
      setUser(u);
      setEmailPassword('');
      setProfileMsg({ ok: true, text: 'Profile saved.' });
    } catch (err) {
      setProfileMsg({ ok: false, text: errorMessage(err) });
    }
  };

  const savePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setPwMsg(null);
    if (next.length < 8) return setPwMsg({ ok: false, text: 'New password must be at least 8 characters.' });
    if (next !== confirm) return setPwMsg({ ok: false, text: 'New passwords do not match.' });
    try {
      await apiClient.changePassword(current, next);
      setCurrent('');
      setNext('');
      setConfirm('');
      setPwMsg({ ok: true, text: 'Password changed. Other devices have been logged out.' });
    } catch (err) {
      setPwMsg({ ok: false, text: errorMessage(err) });
    }
  };

  const deleteAccount = async (e: React.FormEvent) => {
    e.preventDefault();
    setDeleteError(null);
    try {
      await apiClient.deleteAccount(deletePw);
      setUser(null);
      navigate('/');
    } catch (err) {
      setDeleteError(errorMessage(err));
    }
  };

  const Msg = ({ m }: { m: { ok: boolean; text: string } | null }) =>
    m ? <p className={`text-sm ${m.ok ? 'text-up' : 'text-down'}`} role="status">{m.text}</p> : null;

  return (
    <div className="space-y-gap max-w-2xl">
      <Section title="Profile" description={`Member since ${user.created_at.slice(0, 10)}`}>
        <form onSubmit={saveProfile} className="space-y-4">
          <div>
            <label htmlFor="a-name" className="label">Display name</label>
            <input id="a-name" value={name} onChange={(e) => setName(e.target.value)} maxLength={50} required className="input-field" />
          </div>
          <div>
            <label htmlFor="a-email" className="label">Email</label>
            <input id="a-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required className="input-field" />
          </div>
          {emailChanged && (
            <div>
              <label htmlFor="a-email-pw" className="label">Current password (required to change email)</label>
              <input id="a-email-pw" type="password" autoComplete="current-password" value={emailPassword} onChange={(e) => setEmailPassword(e.target.value)} required className="input-field" />
            </div>
          )}
          <Msg m={profileMsg} />
          <button type="submit" className="btn-primary">Save profile</button>
        </form>
      </Section>

      <Section title="Change password">
        <form onSubmit={savePassword} className="space-y-4">
          <div>
            <label htmlFor="p-current" className="label">Current password</label>
            <input id="p-current" type="password" autoComplete="current-password" value={current} onChange={(e) => setCurrent(e.target.value)} required className="input-field" />
          </div>
          <div>
            <label htmlFor="p-new" className="label">New password</label>
            <input id="p-new" type="password" autoComplete="new-password" value={next} onChange={(e) => setNext(e.target.value)} required minLength={8} className="input-field" />
            <StrengthMeter password={next} />
          </div>
          <div>
            <label htmlFor="p-confirm" className="label">Confirm new password</label>
            <input id="p-confirm" type="password" autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} required className="input-field" />
          </div>
          <Msg m={pwMsg} />
          <button type="submit" className="btn-primary">Update password</button>
        </form>
      </Section>

      <Section title="Session">
        <button
          type="button"
          className="btn-secondary"
          onClick={async () => {
            await logout();
            navigate('/');
          }}
        >
          Log out
        </button>
      </Section>

      <section className="panel-card border-down/40 space-y-4">
        <div>
          <h2 className="font-semibold text-lg text-down">Delete account</h2>
          <p className="text-sm text-muted">Permanently removes your account, watchlist and saved settings. This cannot be undone.</p>
        </div>
        <form onSubmit={deleteAccount} className="space-y-4">
          {deleteError && <ErrorMessage message={deleteError} />}
          <div>
            <label htmlFor="del-pw" className="label">Password</label>
            <input id="del-pw" type="password" autoComplete="current-password" value={deletePw} onChange={(e) => setDeletePw(e.target.value)} required className="input-field" />
          </div>
          <div>
            <label htmlFor="del-confirm" className="label">Type DELETE to confirm</label>
            <input id="del-confirm" value={deleteConfirm} onChange={(e) => setDeleteConfirm(e.target.value)} className="input-field" />
          </div>
          <button type="submit" disabled={deleteConfirm !== 'DELETE' || !deletePw} className="btn-danger">Delete my account</button>
        </form>
      </section>
    </div>
  );
};

// ------------------------------------------------------------------ page
const Settings: React.FC = () => {
  const { prefs, update, reset, saveState, synced } = usePreferences();
  const [params, setParams] = useSearchParams();
  const tab = (TABS.find((t) => t.id === params.get('tab'))?.id ?? 'appearance') as Tab;

  const status = !synced
    ? 'Saved in this browser. Log in to sync across devices.'
    : saveState === 'saving'
      ? 'Saving...'
      : saveState === 'error'
        ? 'Could not save to your account. Changes are kept in this browser.'
        : 'All changes saved to your account.';

  return (
    <PageContainer>
      <PageTitle
        title="Settings"
        subtitle={<span className={saveState === 'error' ? 'text-down' : ''}>{status}</span>}
        actions={
          tab !== 'account' && (
            <button type="button" onClick={() => window.confirm('Reset all appearance, dashboard and default settings?') && reset()} className="btn-secondary">
              Reset to defaults
            </button>
          )
        }
      />
      <div className="flex flex-wrap gap-1 mb-gap border-b border-line/10" role="tablist">
        {TABS.map((t) => (
          <button
            key={t.id}
            role="tab"
            aria-selected={tab === t.id}
            onClick={() => setParams({ tab: t.id }, { replace: true })}
            className={`px-4 py-2.5 text-sm font-medium -mb-px border-b-2 transition-colors ${tab === t.id ? 'border-accent text-fg' : 'border-transparent text-muted hover:text-fg'}`}
          >
            {t.label}
          </button>
        ))}
      </div>
      {tab === 'appearance' && <AppearanceTab prefs={prefs} update={update} />}
      {tab === 'dashboard' && <DashboardTab prefs={prefs} update={update} />}
      {tab === 'defaults' && <DefaultsTab prefs={prefs} update={update} />}
      {tab === 'account' && <AccountTab />}
    </PageContainer>
  );
};

export default Settings;
