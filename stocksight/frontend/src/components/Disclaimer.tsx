import React from 'react';

const Disclaimer: React.FC<{ compact?: boolean }> = ({ compact }) => (
  <div className={`bg-accent/10 border border-accent/30 rounded-card ${compact ? 'p-3' : 'p-5'} flex items-start gap-3`}>
    <svg className="w-5 h-5 text-accent mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20" aria-hidden>
      <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
    </svg>
    <div>
      <h3 className="font-semibold text-accent text-sm mb-1">Educational purposes only</h3>
      <p className="text-xs text-muted leading-relaxed">
        Not financial advice. AI forecasts are frequently wrong, and past performance does not indicate future results.
        Market data comes from Yahoo Finance and may be delayed.
      </p>
    </div>
  </div>
);

export default Disclaimer;
