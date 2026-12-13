import { getTeamColor } from '../../lib/f1-theme';
import type { Driver } from '../../types/f1';

interface Props {
  driver: Driver;
  showNumber?: boolean;
  size?: 'sm' | 'md' | 'lg';
}

export const DriverBadge = ({ driver, showNumber = true, size = 'md' }: Props) => {
  const teamColor = getTeamColor(driver.team_id || driver.constructor?.constructor_id);
  const sizeClasses = size === 'sm' ? 'text-xs' : size === 'lg' ? 'text-base font-bold' : 'text-sm font-medium';

  return (
    <div className={`inline-flex items-center gap-2 ${sizeClasses}`}>
      <div 
        className="w-1.5 h-4 rounded-full flex-shrink-0" 
        style={{ backgroundColor: teamColor }} 
      />
      {showNumber && driver.permanent_number && (
        <span className="font-mono text-xs font-semibold px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700">
          {driver.permanent_number}
        </span>
      )}
      <span className="text-slate-100 font-semibold">{driver.full_name}</span>
      <span className="text-slate-400 font-mono text-xs uppercase tracking-wider">({driver.code})</span>
    </div>
  );
};
