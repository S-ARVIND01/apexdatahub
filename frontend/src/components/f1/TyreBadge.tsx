import React from 'react';
import { TYRE_COMPOUNDS } from '../../lib/f1-theme';

interface Props {
  compound: string;
  laps?: number;
  size?: 'sm' | 'md';
}

export const TyreBadge: React.FC<Props> = ({ compound, laps, size = 'md' }) => {
  const compKey = compound.toUpperCase();
  const meta = TYRE_COMPOUNDS[compKey] || {
    name: compound,
    bg: 'bg-slate-800',
    text: 'text-slate-300',
    border: 'border-slate-600',
    label: compKey[0] || '?'
  };

  return (
    <div className="inline-flex items-center gap-1.5">
      <div 
        className={`flex items-center justify-center font-black rounded-full border ${meta.bg} ${meta.text} ${meta.border} ${
          size === 'sm' ? 'w-5 h-5 text-[10px]' : 'w-6 h-6 text-xs'
        }`}
        title={`${meta.name} compound`}
        role="img" aria-label={`${meta.name} compound`}
      >
        {meta.label}
      </div>
      {laps !== undefined && (
        <span className="text-xs font-mono text-slate-400">{laps}L</span>
      )}
    </div>
  );
};
