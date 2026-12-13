export interface TeamTheme {
  primary: string;
  secondary: string;
  text: string;
  border: string;
}

export const TEAM_COLORS: Record<string, TeamTheme> = {
  mclaren: { primary: '#FF8000', secondary: '#000000', text: '#FF8000', border: 'border-orange-500/40' },
  ferrari: { primary: '#E8002D', secondary: '#FFF200', text: '#EF4444', border: 'border-red-600/40' },
  red_bull: { primary: '#3671C6', secondary: '#FCD800', text: '#38BDF8', border: 'border-blue-600/40' },
  mercedes: { primary: '#27F4D2', secondary: '#00A19B', text: '#2DD4BF', border: 'border-teal-400/40' },
  aston_martin: { primary: '#229971', secondary: '#CEDC00', text: '#34D399', border: 'border-emerald-600/40' },
  alpine: { primary: '#0093CC', secondary: '#FF87BC', text: '#38BDF8', border: 'border-sky-500/40' },
  haas: { primary: '#B6BABD', secondary: '#E6002B', text: '#E2E8F0', border: 'border-slate-500/40' },
  rb: { primary: '#6692FF', secondary: '#FFFFFF', text: '#818CF8', border: 'border-indigo-500/40' },
  williams: { primary: '#64C4FF', secondary: '#041E42', text: '#60A5FA', border: 'border-blue-400/40' },
  sauber: { primary: '#52E252', secondary: '#000000', text: '#4ADE80', border: 'border-green-500/40' }
};

export const TYRE_COMPOUNDS: Record<string, { name: string; bg: string; text: string; border: string; label: string }> = {
  SOFT: { name: 'Soft', bg: 'bg-red-500/10', text: 'text-red-400', border: 'border-red-500/40', label: 'S' },
  MEDIUM: { name: 'Medium', bg: 'bg-yellow-500/10', text: 'text-yellow-400', border: 'border-yellow-500/40', label: 'M' },
  HARD: { name: 'Hard', bg: 'bg-slate-100/10', text: 'text-slate-200', border: 'border-slate-300/40', label: 'H' },
  INTERMEDIATE: { name: 'Intermediate', bg: 'bg-green-500/10', text: 'text-green-400', border: 'border-green-500/40', label: 'I' },
  WET: { name: 'Wet', bg: 'bg-blue-500/10', text: 'text-blue-400', border: 'border-blue-500/40', label: 'W' }
};

export function getTeamColor(teamId?: string): string {
  if (!teamId) return '#64748B';
  return TEAM_COLORS[teamId]?.primary || '#64748B';
}

/** Keep source colours in swatches and add contrast where colour carries data. */
export function dataColor(color: string, usage: 'trace' | 'label' = 'trace'): string {
  const mix = usage === 'label' ? '--label-mix' : '--trace-mix';
  return `color-mix(in srgb, ${color}, var(--trace-ink) var(${mix}))`;
}
