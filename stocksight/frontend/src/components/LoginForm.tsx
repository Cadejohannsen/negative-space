import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { errorMessage } from '../api/client';
import ErrorMessage from './ErrorMessage';
import { useAuth } from '../context/AuthContext';

/**
 * The email + password form. Used by the Login page and by the login panel
 * that sits beside the welcome intro.
 */
const LoginForm: React.FC<{
  /** Called after a successful login. */
  onSuccess: () => void;
  /** Passed on to the Register page so it can send them back afterwards. */
  from?: string;
  /** Called when they follow the "Create an account" link. */
  onRegisterClick?: () => void;
  /** Prefix for input ids, so two forms on one page would not clash. */
  idPrefix?: string;
}> = ({ onSuccess, from = '/dashboard', onRegisterClick, idPrefix = '' }) => {
  const { login } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(email, password);
      onSuccess();
    } catch (err) {
      setError(errorMessage(err, 'Login failed.'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <form onSubmit={submit} className="space-y-4">
        {error && <ErrorMessage message={error} />}
        <div>
          <label htmlFor={`${idPrefix}email`} className="label">Email</label>
          <input id={`${idPrefix}email`} type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="input-field" />
        </div>
        <div>
          <label htmlFor={`${idPrefix}password`} className="label">Password</label>
          <input id={`${idPrefix}password`} type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} className="input-field" />
        </div>
        <button type="submit" disabled={busy} className="btn-primary w-full py-3">
          {busy ? 'Logging in...' : 'Log in'}
        </button>
      </form>
      <p className="text-sm text-muted mt-6 text-center">
        New to MarketMag?{' '}
        <Link to="/register" state={{ from }} onClick={onRegisterClick} className="text-accent hover:underline">Create an account</Link>
      </p>
    </>
  );
};

export default LoginForm;
