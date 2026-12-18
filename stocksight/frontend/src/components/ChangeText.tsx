import React from 'react';
import { formatNumber, formatPercent } from '../lib/format';

interface ChangeTextProps {
  change?: number | null;
  percent?: number | null;
  className?: string;
  showArrow?: boolean;
}

/** Price change coloured by direction, with an arrow so colour is never the only cue. */
const ChangeText: React.FC<ChangeTextProps> = ({ change, percent, className = '', showArrow = true }) => {
  const value = percent ?? change ?? 0;
  const tone = value > 0 ? 'text-up' : value < 0 ? 'text-down' : 'text-muted';
  const arrow = value > 0 ? '▲' : value < 0 ? '▼' : '';
  const hasChange = change !== undefined && change !== null;
  const hasPercent = percent !== undefined && percent !== null;
  return (
    <span className={`${tone} tabular-nums ${className}`}>
      {showArrow && arrow && (
        <span className="text-[0.7em] mr-1" aria-hidden>
          {arrow}
        </span>
      )}
      {hasChange && `${change > 0 ? '+' : ''}${formatNumber(change)} `}
      {hasPercent && (hasChange ? `(${formatPercent(percent)})` : formatPercent(percent))}
    </span>
  );
};

export default ChangeText;
