import React, { useEffect, useRef, useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { usePreferences } from '../context/PreferencesContext';
import TickerSearch from './TickerSearch';

const LINKS = [
  { to: '/dashboard', label: 'Dashboard' },
  { to: '/predictions', label: 'AI Predictions' },
  { to: '/about', label: 'About' },
  { to: '/contact', label: 'Contact' },
];

const Navigation: React.FC = () => {
  const { user, logout } = useAuth();
  const { prefs, update, colors } = usePreferences();
  const navigate = useNavigate();
  const location = useLocation();
  const [scrolled, setScrolled] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 20);
    window.addEventListener('scroll', onScroll);
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  useEffect(() => {
    setMobileOpen(false);
    setMenuOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    const onClick = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) setMenuOpen(false);
    };
    document.addEventListener('mousedown', onClick);
    return () => document.removeEventListener('mousedown', onClick);
  }, []);

  const toggleTheme = () => update({ theme: colors.mode === 'dark' ? 'light' : 'dark' });

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  const initials = (user?.display_name || '?')
    .split(/\s+/)
    .map((p) => p[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  return (
    <nav
      className={`fixed top-0 left-0 right-0 z-50 transition-all duration-300 ${
        scrolled || mobileOpen ? 'bg-canvas/85 backdrop-blur-md border-b border-line/10' : 'bg-transparent'
      }`}
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-3">
        <div className="flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center gap-3 flex-shrink-0">
            <div className="w-9 h-9 bg-accent rounded-btn flex items-center justify-center">
              <svg className="w-5 h-5 text-accent-fg" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden>
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
              </svg>
            </div>
            <span className="font-bebas text-2xl tracking-wider text-fg">MARKETMAG</span>
          </Link>

          <div className="hidden lg:flex items-center gap-6">
            {LINKS.map((l) => (
              <NavLink key={l.to} to={l.to} className={({ isActive }) => `nav-link py-1 ${isActive ? 'active' : ''}`}>
                {l.label}
              </NavLink>
            ))}
          </div>

          <div className="hidden md:block flex-1 max-w-xs">
            <TickerSearch />
          </div>

          <div className="flex items-center gap-2">
            <button onClick={toggleTheme} className="btn-ghost px-2.5" aria-label={`Switch to ${colors.mode === 'dark' ? 'light' : 'dark'} mode`} title="Toggle light/dark">
              {colors.mode === 'dark' ? '☀' : '☾'}
            </button>

            {user ? (
              <div className="relative" ref={menuRef}>
                <button
                  onClick={() => setMenuOpen((o) => !o)}
                  className="w-9 h-9 rounded-full bg-accent text-accent-fg text-sm font-semibold flex items-center justify-center"
                  aria-haspopup="menu"
                  aria-expanded={menuOpen}
                  aria-label="Account menu"
                >
                  {initials}
                </button>
                {menuOpen && (
                  <div role="menu" className="absolute right-0 mt-2 w-56 bg-surface border border-line/15 rounded-card shadow-xl py-2">
                    <div className="px-4 py-2 border-b border-line/10 mb-1">
                      <p className="text-sm font-semibold text-fg truncate">{user.display_name}</p>
                      <p className="text-xs text-muted truncate">{user.email}</p>
                    </div>
                    <Link role="menuitem" to="/dashboard" className="block px-4 py-2 text-sm text-muted hover:text-fg hover:bg-line/5">Dashboard</Link>
                    <Link role="menuitem" to="/settings" className="block px-4 py-2 text-sm text-muted hover:text-fg hover:bg-line/5">Settings & appearance</Link>
                    <Link role="menuitem" to="/settings?tab=account" className="block px-4 py-2 text-sm text-muted hover:text-fg hover:bg-line/5">Account</Link>
                    <button role="menuitem" onClick={handleLogout} className="w-full text-left px-4 py-2 text-sm text-down hover:bg-line/5">
                      Log out
                    </button>
                  </div>
                )}
              </div>
            ) : (
              <div className="hidden sm:flex items-center gap-2">
                <Link to="/settings" className="btn-ghost px-3" title="Customize appearance">Customize</Link>
                <Link to="/login" className="btn-secondary py-2">Log in</Link>
                <Link to="/register" className="btn-primary py-2">Sign up</Link>
              </div>
            )}

            <button className="lg:hidden btn-ghost px-2.5" onClick={() => setMobileOpen((o) => !o)} aria-label="Toggle menu" aria-expanded={mobileOpen}>
              {mobileOpen ? '✕' : '☰'}
            </button>
          </div>
        </div>

        {mobileOpen && (
          <div className="lg:hidden pt-4 pb-2 space-y-3">
            <TickerSearch className="md:hidden" />
            <div className="flex flex-col">
              {LINKS.map((l) => (
                <NavLink key={l.to} to={l.to} className={({ isActive }) => `py-2 ${isActive ? 'text-fg font-semibold' : 'text-muted'}`}>
                  {l.label}
                </NavLink>
              ))}
              <NavLink to="/settings" className="py-2 text-muted">Settings</NavLink>
              {!user && (
                <div className="flex gap-2 pt-2">
                  <Link to="/login" className="btn-secondary flex-1">Log in</Link>
                  <Link to="/register" className="btn-primary flex-1">Sign up</Link>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
      {prefs.theme === 'system' && <span className="sr-only">Following system colour scheme</span>}
    </nav>
  );
};

export default Navigation;
