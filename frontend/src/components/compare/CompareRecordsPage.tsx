import { PageHeader } from '../layout/PageHeader';
import { useState } from 'react';
import { ComparisonPanel } from './ComparisonPanel';
import { RecordsPanel } from './RecordsPanel';

export function CompareRecordsPage({ years, selectedYear, selectedRace }:
  { years: number[]; selectedYear: number; selectedRace: string }) {
  const [view, setView] = useState<'Compare' | 'Records'>('Compare');
  return <div className="space-y-5">
    <PageHeader title="Compare &amp; Records"
      description="Align driver, constructor and race metrics across the historical archive." />
    <div className="flex gap-3" aria-label="Compare and records views">
      {(['Compare', 'Records'] as const).map((item) => (
        <button key={item} type="button" aria-pressed={item === view} onClick={() => setView(item)}
          className={`rounded-lg border px-4 py-2 font-semibold ${item === view
            ? 'border-red-500/40 bg-red-500/10 text-negative' : 'border-slate-700 text-slate-300'}`}>{item}</button>
      ))}
    </div>
    {view === 'Compare' ? <ComparisonPanel years={years} selectedYear={selectedYear} selectedRace={selectedRace} /> : <RecordsPanel />}
  </div>;
}
