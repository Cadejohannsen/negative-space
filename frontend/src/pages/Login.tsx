import React from 'react';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';
import LoginForm from '../components/LoginForm';
import { useAuth } from '../context/AuthContext';

export const AuthCard: React.FC<{ title: string; subtitle: string; children: React.ReactNode }> = ({ title, subtitle, children }) => (
  <div className="min-h-[80vh] flex items-center justify-center px-4 pt-24 pb-12">
    <div className="panel-card w-full max-w-md" style={{ padding: '2rem' }}>
      <h1 className="font-head text-4xl text-fg mb-1">{title}</h1>
      <p className="text-muted text-sm mb-6">{subtitle}</p>
      {children}
    </div>
  </div>
);

const Login: React.FC = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from || '/dashboard';

  if (user) return <Navigate to={from} replace />;

  return (
    <AuthCard title="Welcome back" subtitle="Log in to see your watchlist, saved layout and preferences.">
      <LoginForm from={from} onSuccess={() => navigate(from, { replace: true })} />
    </AuthCard>
  );
};

export default Login;
