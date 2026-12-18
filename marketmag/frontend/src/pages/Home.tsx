import React from 'react';
import { Link } from 'react-router-dom';
import Disclaimer from '../components/Disclaimer';
import PicksWidget from '../components/widgets/PicksWidget';
import MarketWidget from '../components/widgets/MarketWidget';
import { useAuth } from '../context/AuthContext';
import { useReveal } from '../hooks';

const FEATURES = [
  { title: 'Live market data', body: 'Prices, charts and indices pulled from Yahoo Finance and refreshed automatically throughout the trading day.' },
  { title: 'Daily AI forecasts', body: 'After every close, models retrain on the newest data and publish 1-day and 5-day forecasts for 30+ popular stocks.' },
  { title: 'Honest track record', body: 'Every past forecast is scored against what actually happened, so you can see how often the AI is right.' },
  { title: 'Make it yours', body: 'Choose light or dark, your accent colour, fonts, chart style, dashboard layout and more. Saved to your account.' },
];

const Home: React.FC = () => {
  const { user } = useAuth();
  useReveal();

  return (
    <div>
      <section className="min-h-[88vh] flex items-center px-4 sm:px-6 lg:px-8 pt-20">
        <div className="max-w-7xl mx-auto w-full">
          <div className="max-w-2xl">
            <h1 className="font-bebas text-fg mb-4 leading-none reveal stagger-1" style={{ fontSize: 'clamp(2.75rem, 8vw, 6rem)', letterSpacing: '0.05em' }}>
              STOCK MARKET
              <br />
              PREDICTION
            </h1>
            <p className="text-muted text-lg mb-8 max-w-lg reveal stagger-2" style={{ fontWeight: 300 }}>
              Up-to-date market data and AI price forecasts with confidence ranges, refreshed after every trading day.
            </p>
            <div className="flex flex-col sm:flex-row gap-4 reveal stagger-3">
              <Link to="/dashboard" className="btn-pill btn-pill-primary">
                {user ? 'Open my dashboard' : 'Explore the dashboard'}
              </Link>
              {user ? (
                <Link to="/predictions" className="btn-pill btn-pill-secondary">Today's AI predictions</Link>
              ) : (
                <Link to="/register" className="btn-pill btn-pill-secondary">Create free account</Link>
              )}
            </div>
          </div>
        </div>
      </section>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-16 space-y-gap">
        <div className="reveal"><MarketWidget /></div>
        <div className="reveal"><PicksWidget count={3} /></div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-card reveal">
          {FEATURES.map((f) => (
            <div key={f.title} className="panel-card">
              <h3 className="font-semibold mb-2">{f.title}</h3>
              <p className="text-sm text-muted leading-relaxed">{f.body}</p>
            </div>
          ))}
        </div>
        <div className="reveal"><Disclaimer /></div>
      </div>
    </div>
  );
};

export default Home;
