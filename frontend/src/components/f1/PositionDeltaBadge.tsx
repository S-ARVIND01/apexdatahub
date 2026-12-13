import React from 'react';
import { ArrowUp, ArrowDown, Minus } from 'lucide-react';

interface Props {
  delta: number;
}

export const PositionDeltaBadge: React.FC<Props> = ({ delta }) => {
  if (delta > 0) {
    return (
      <span className="inline-flex items-center gap-0.5 text-xs font-bold text-positive bg-emerald-500/10 border border-emerald-500/20 px-1.5 py-0.5 rounded">
        <ArrowUp className="w-3 h-3 text-positive" />
        +{delta}
      </span>
    );
  }
  if (delta < 0) {
    return (
      <span className="inline-flex items-center gap-0.5 text-xs font-bold text-negative bg-rose-500/10 border border-rose-500/20 px-1.5 py-0.5 rounded">
        <ArrowDown className="w-3 h-3 text-negative" />
        {delta}
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-0.5 text-xs font-bold text-slate-400 bg-slate-800/40 border border-slate-700/50 px-1.5 py-0.5 rounded">
      <Minus className="w-3 h-3 text-slate-400" />
      0
    </span>
  );
};
