import React from 'react';
import { Link, Outlet } from 'react-router-dom';
import Background from './Background';
import Navigation from './Navigation';

const Layout: React.FC = () => (
  <div className="min-h-screen flex flex-col relative">
    <Background />
    <Navigation />
    <main className="flex-1 relative z-10">
      <Outlet />
    </main>
    <footer className="relative z-10 border-t border-line/10 bg-canvas/60 backdrop-blur-sm">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 flex flex-col sm:flex-row gap-3 items-center justify-between text-xs text-muted">
        <p>Market data from Yahoo Finance. Forecasts are for education only and are not financial advice.</p>
        <div className="flex gap-4">
          <Link to="/predictions" className="hover:text-fg">AI Predictions</Link>
          <Link to="/settings" className="hover:text-fg">Settings</Link>
          <Link to="/about" className="hover:text-fg">About</Link>
        </div>
      </div>
    </footer>
  </div>
);

export const PageContainer: React.FC<{ children: React.ReactNode; className?: string }> = ({ children, className = '' }) => (
  <div className={`max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-24 pb-16 ${className}`}>{children}</div>
);

export const PageTitle: React.FC<{ title: string; subtitle?: React.ReactNode; actions?: React.ReactNode }> = ({ title, subtitle, actions }) => (
  <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-gap">
    <div>
      <h1 className="font-head text-fg text-4xl md:text-5xl leading-none">{title}</h1>
      {subtitle && <div className="text-muted mt-2 text-sm">{subtitle}</div>}
    </div>
    {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
  </div>
);

export default Layout;
