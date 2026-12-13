import type { CSSProperties } from 'react';
import type { RaceResult } from '../../types/f1';
import { getTeamColor } from '../../lib/f1-theme';

export function PodiumHero({ podium }: { podium: RaceResult[] }) {
  return <ol className="podium-board">
    {[...podium].sort((a, b) => (a.finish_position ?? 99) - (b.finish_position ?? 99)).map((result) => {
      const position = result.finish_position;
      const driverNumber = result.driver.permanent_number ?? result.driver.driver_number;
      return <li key={result.result_id} className="podium-result"
        style={{ '--team': result.constructor.color_hex || getTeamColor(result.constructor.constructor_id) } as CSSProperties}>
        <span className="podium-position">P{position ?? '—'}</span>
        <h3>{result.driver.full_name}</h3>
        <p className="text-slate-400">{result.constructor.name}{driverNumber != null && <span className="font-mono"> · #{driverNumber}</span>}</p>
        <dl>
          <div><dt>{position === 1 ? 'Finish time' : 'Gap'}</dt><dd>{(position === 1 ? result.time_string : result.gap_to_leader || result.time_string) || '—'}</dd></div>
          <div><dt>Grid</dt><dd>{result.grid_position > 0 ? `P${result.grid_position}` : '—'}</dd></div>
          <div><dt>Points</dt><dd>{result.points}</dd></div>
        </dl>
      </li>;
    })}
  </ol>;
}
