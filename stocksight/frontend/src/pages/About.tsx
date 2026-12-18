import React from 'react';
import Disclaimer from '../components/Disclaimer';
import { PageContainer, PageTitle } from '../components/Layout';
import { useReveal } from '../hooks';

const STEPS = [
  { title: '1. Fresh data', body: 'Daily and intraday prices come from Yahoo Finance. Quotes refresh automatically while you browse, and a background job checks for each new trading session.' },
  { title: '2. Indicators', body: 'Each history is turned into 28 features: returns, moving averages, RSI, MACD, Bollinger Bands, volatility, volume changes and lagged prices.' },
  { title: '3. Training', body: 'Ridge, Random Forest, Gradient Boosting or an ensemble of all three learn to predict the next day’s return from two years of history.' },
  { title: '4. Honest testing', body: 'The newest 20% of history is held back. Accuracy is measured only on that unseen period and compared against a simple baseline.' },
  { title: '5. Forecasting', body: 'Multi-day forecasts are built one day at a time. The confidence range comes from the model’s real test errors and widens further out.' },
  { title: '6. Daily scorecard', body: 'After every close the AI publishes new calls for 30+ stocks plus everyone’s watchlists, then grades older calls against what happened.' },
];

const About: React.FC = () => {
  useReveal();
  return (
    <PageContainer>
      <PageTitle title="About MarketMag" subtitle="An AI stock forecasting playground built for learning, not trading." />
      <div className="space-y-gap">
        <div className="panel-card reveal">
          <p className="text-muted leading-relaxed">
            MarketMag pairs live market data with machine-learning forecasts so you can see what simple AI models expect a stock to do,
            how confident they are, and how often they have been right. Create an account to keep a watchlist and make the site look exactly how you like.
          </p>
        </div>
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-card">
          {STEPS.map((s) => (
            <div key={s.title} className="panel-card reveal">
              <h3 className="font-semibold mb-2">{s.title}</h3>
              <p className="text-sm text-muted leading-relaxed">{s.body}</p>
            </div>
          ))}
        </div>
        <div className="panel-card reveal">
          <h3 className="font-semibold mb-2">Limitations</h3>
          <ul className="text-sm text-muted list-disc list-inside space-y-1">
            <li>Models only see prices and volume, not news, earnings or fundamentals.</li>
            <li>Daily stock returns are mostly noise, so direction hit rates near 50% are normal.</li>
            <li>Confidence ranges assume errors behave like the recent past, which fails during shocks.</li>
            <li>Yahoo Finance data can be delayed or occasionally missing.</li>
          </ul>
        </div>
        <Disclaimer />
      </div>
    </PageContainer>
  );
};

export default About;
