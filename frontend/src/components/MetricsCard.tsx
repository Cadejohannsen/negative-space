import React from 'react';
import type { BaselineMetrics, ModelMetrics } from '../types';

interface MetricsCardProps {
  metrics: ModelMetrics;
  baselineMetrics: BaselineMetrics;
  beatsBaseline: boolean;
}

const ITEMS: { key: keyof ModelMetrics; label: string; help: string; scale: number; lowerIsBetter: boolean }[] = [
  { key: 'directional_accuracy', label: 'Direction hit rate', help: 'How often the model called up vs. down correctly on the held-out test period. 50% is a coin flip.', scale: 1, lowerIsBetter: false },
  { key: 'mape', label: 'Price error (MAPE)', help: 'Average percentage miss on the next-day closing price.', scale: 1, lowerIsBetter: true },
  { key: 'mae', label: 'Avg. return error', help: 'Mean absolute error of the predicted daily return, in percentage points.', scale: 100, lowerIsBetter: true },
  { key: 'rmse', label: 'RMSE', help: 'Root mean squared error of the daily return, in percentage points. Punishes big misses.', scale: 100, lowerIsBetter: true },
];

const MetricsCard: React.FC<MetricsCardProps> = ({ metrics, baselineMetrics, beatsBaseline }) => (
  <div className="w-full">
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 mb-4">
      {ITEMS.map((item) => {
        const model = metrics[item.key] * item.scale;
        const base = baselineMetrics[item.key] * item.scale;
        const better = item.lowerIsBetter ? model < base : model > base;
        return (
          <div key={item.key} className="panel-flat p-4" title={item.help}>
            <p className="text-xs text-muted mb-1">{item.label}</p>
            <p className={`text-2xl font-semibold tabular-nums ${better ? 'text-up' : 'text-fg'}`}>{model.toFixed(2)}%</p>
            <p className="text-xs text-muted mt-1 tabular-nums">Baseline {base.toFixed(2)}%</p>
          </div>
        );
      })}
    </div>
    <div className={`rounded-card border p-4 ${beatsBaseline ? 'border-up/40 bg-up/10' : 'border-line/15 bg-line/5'}`}>
      <p className={`text-sm font-medium ${beatsBaseline ? 'text-up' : 'text-muted'}`}>
        {beatsBaseline ? '✓ This model beat the baseline on recent test data' : '✗ This model did not beat the baseline on recent test data'}
      </p>
      <p className="text-xs text-muted mt-1 leading-relaxed">
        The baseline assumes tomorrow repeats today's move. A model must have a lower error and an equal or better hit rate to beat it.
        Scores come from the most recent 20% of history, which the model never saw during training.
      </p>
    </div>
  </div>
);

export default MetricsCard;
