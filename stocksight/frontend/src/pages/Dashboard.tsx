import React from 'react';
import { Link } from 'react-router-dom';
import Disclaimer from '../components/Disclaimer';
import { PageContainer, PageTitle } from '../components/Layout';
import SearchBar from '../components/SearchBar';
import MarketWidget from '../components/widgets/MarketWidget';
import PicksWidget from '../components/widgets/PicksWidget';
import WatchlistWidget from '../components/widgets/WatchlistWidget';
import { useAuth } from '../context/AuthContext';
import { usePreferences } from '../context/PreferencesContext';
import { greeting } from '../lib/format';
import type { WidgetId } from '../types';

const QuickPredictWidget: React.FC = () => (
  <section className="panel-card">
    <h2 className="font-semibold text-lg mb-4">Quick predict</h2>
    <SearchBar />
  </section>
);

const WIDGETS: Record<WidgetId, React.FC> = {
  market: () => <MarketWidget />,
  picks: () => <PicksWidget />,
  watchlist: WatchlistWidget,
  quickPredict: QuickPredictWidget,
};

const Dashboard: React.FC = () => {
  const { user } = useAuth();
  const { prefs } = usePreferences();
  const visible = prefs.dashboard_widgets.filter((w) => w.visible);

  return (
    <PageContainer>
      <PageTitle
        title={user ? `${greeting()}, ${user.display_name.split(' ')[0]}` : 'Dashboard'}
        subtitle="Live prices from Yahoo Finance with daily AI forecasts."
        actions={<Link to="/settings?tab=dashboard" className="btn-secondary">Customize dashboard</Link>}
      />
      <div className="space-y-gap">
        {visible.length === 0 && (
          <div className="panel-card text-center py-12">
            <p className="text-muted mb-4">All dashboard widgets are hidden.</p>
            <Link to="/settings?tab=dashboard" className="btn-primary">Choose widgets</Link>
          </div>
        )}
        {visible.map((w) => {
          const Widget = WIDGETS[w.id];
          return <Widget key={w.id} />;
        })}
        <Disclaimer compact />
      </div>
    </PageContainer>
  );
};

export default Dashboard;
