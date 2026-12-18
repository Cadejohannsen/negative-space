import React from 'react';
import type { Signal } from '../types';

const STYLES: Record<Signal, string> = {
  Bullish: 'bg-up/15 text-up border-up/30',
  Bearish: 'bg-down/15 text-down border-down/30',
  Neutral: 'bg-line/10 text-muted border-line/20',
};
const ICONS: Record<Signal, string> = { Bullish: '▲', Bearish: '▼', Neutral: '●' };

const SignalBadge: React.FC<{ signal: Signal; size?: 'sm' | 'md' }> = ({ signal, size = 'sm' }) => (
  <span
    className={`inline-flex items-center gap-1 border rounded-btn font-medium ${STYLES[signal]} ${
      size === 'sm' ? 'px-2 py-0.5 text-xs' : 'px-3 py-1 text-sm'
    }`}
  >
    <span aria-hidden className="text-[0.7em]">
      {ICONS[signal]}
    </span>
    {signal}
  </span>
);

export default SignalBadge;
