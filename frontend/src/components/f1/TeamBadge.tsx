import { dataColor, getTeamColor } from '../../lib/f1-theme';
import type { Constructor } from '../../types/f1';

interface Props {
  constructor: Constructor;
  size?: 'sm' | 'md';
}

export const TeamBadge = ({ constructor, size = 'md' }: Props) => {
  const color = getTeamColor(constructor.constructor_id);

  return (
    <span 
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full font-medium ${
        size === 'sm' ? 'text-xs' : 'text-sm'
      } border`}
      style={{
        backgroundColor: `${color}15`,
        borderColor: `${color}40`,
        color: dataColor(color, 'label')
      }}
    >
      <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: color }} />
      {constructor.name}
    </span>
  );
};
