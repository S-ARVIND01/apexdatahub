import { dataColor } from '../../lib/f1-theme';
import React from 'react';

interface Props {
  label: string;
  value: React.ReactNode;
  sub?: string;
  accent?: string;
}

/** Small metric tile used by the driver / team profile views. */
export const StatTile: React.FC<Props> = ({ label, value, sub, accent }) => (
  <div className="bg-slate-900 border border-slate-800 rounded-xl p-3">
    <span className="text-slate-500 text-[10px] uppercase font-mono block truncate">{label}</span>
    <span
      className="font-bold text-ink text-lg font-mono leading-tight"
      style={accent ? { color: dataColor(accent, 'label') } : undefined}
    >
      {value}
    </span>
    {sub != null && (
      <span className="text-slate-400 text-[11px] font-mono block truncate">{sub}</span>
    )}
  </div>
);
