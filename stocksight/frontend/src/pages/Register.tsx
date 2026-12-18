import React, { useState } from 'react';
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom';
import { errorMessage } from '../api/client';
import ErrorMessage from '../components/ErrorMessage';
import { useAuth } from '../context/AuthContext';
import { usePreferences } from '../context/PreferencesContext';
import { AuthCard } from './Login';

export function passwordStrength(pw: string): { score: number; label: string } {
  let score = 0;
  if (pw.length >= 8) score++;
  if (pw.length >= 12) score++;
  if (/[A-Z]/.test(pw) && /[a-z]/.test(pw)) score++;
  if (/\d/.test(pw)) score++;
  if (/[^A-Za-z0-9]/.test(pw)) score++;
  const labels = ['Too short', 'Weak', 'Fair', 'Good', 'Strong', 'Very strong'];
  return { score, label: pw.length < 8 ? labels[0] : labels[score] };
}

export const StrengthMeter: React.FC<{ password: string }> = ({ password }) => {
  if (!password) return null;
  const { score, label } = passwordStrength(password);
  return (
    <div className="mt-2" aria-live="polite">
      <div className="flex gap-1">
        {[0, 1, 2, 3, 4].map((i) => (
          <div key={i} className={`h-1 flex-1 rounded ${i < score ? (score >= 4 ? 'bg-up' : score >= 3 ? 'bg-accent' : 'bg-down') : 'bg-line/15'}`} />
        ))}
      </div>
      <p className="text-xs text-muted mt-1">{label}</p>
    </div>
  );
};

const Register: React.FC = () => {
  const { user, register } = useAuth();
  const { prefs } = usePreferences();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from || '/dashboard';
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (user && !busy) return <Navigate to={from} replace />;

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (password.length < 8) return setError('Password must be at least 8 characters.');
    if (password !== confirm) return setError('Passwords do not match.');
    setBusy(true);
    try {
      // Appearance choices made before signing up are stored with the new account.
      await register(email, password, name, prefs);
      navigate(from, { replace: true });
    } catch (err) {
      setError(errorMessage(err, 'Sign up failed.'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthCard title="Create account" subtitle="Save a watchlist, customise your dashboard and sync settings across devices.">
      <form onSubmit={submit} className="space-y-4">
        {error && <ErrorMessage message={error} />}
        <div>
          <label htmlFor="name" className="label">Display name</label>
          <input id="name" autoComplete="name" required maxLength={50} value={name} onChange={(e) => setName(e.target.value)} className="input-field" />
        </div>
        <div>
          <label htmlFor="email" className="label">Email</label>
          <input id="email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="input-field" />
        </div>
        <div>
          <label htmlFor="password" className="label">Password</label>
          <input id="password" type="password" autoComplete="new-password" required minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} className="input-field" />
          <StrengthMeter password={password} />
        </div>
        <div>
          <label htmlFor="confirm" className="label">Confirm password</label>
          <input id="confirm" type="password" autoComplete="new-password" required value={confirm} onChange={(e) => setConfirm(e.target.value)} className="input-field" />
        </div>
        <button type="submit" disabled={busy} className="btn-primary w-full py-3">
          {busy ? 'Creating account...' : 'Create account'}
        </button>
      </form>
      <p className="text-sm text-muted mt-6 text-center">
        Already have an account?{' '}
        <Link to="/login" state={{ from }} className="text-accent hover:underline">Log in</Link>
      </p>
    </AuthCard>
  );
};

export default Register;
