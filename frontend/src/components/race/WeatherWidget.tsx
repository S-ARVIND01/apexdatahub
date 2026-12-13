import { Thermometer, Wind, Droplets, CloudRain, Sun } from 'lucide-react';
import type { Weather } from '../../types/f1';

interface Props {
  weather?: Weather;
  weatherSummary?: string;
}

export const WeatherWidget = ({ weather, weatherSummary }: Props) => {
  if (!weather && !weatherSummary) return null;

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex flex-wrap items-center justify-between gap-4">
      <div className="flex items-center gap-2">
        {weather?.rainfall ? (
          <CloudRain className="w-5 h-5 text-info" />
        ) : (
          <Sun className="w-5 h-5 text-amber-ink" />
        )}
        <span className="text-xs uppercase font-mono tracking-wider text-slate-400">Track Conditions</span>
        <span className="text-sm font-bold text-slate-200">
          {weatherSummary || (weather?.rainfall ? 'Wet / Rain' : 'Dry')}
        </span>
      </div>

      <div className="flex min-w-0 flex-wrap items-center gap-x-5 gap-y-2 text-xs font-mono">
        {weather?.air_temp_celsius != null && (
          <div className="flex items-center gap-1.5">
            <Thermometer className="w-4 h-4 text-negative" />
            <span className="text-slate-400">AIR:</span>
            <span className="font-bold text-slate-200">{weather.air_temp_celsius}°C</span>
          </div>
        )}

        {weather?.track_temp_celsius != null && (
          <div className="flex items-center gap-1.5">
            <Thermometer className="w-4 h-4 text-orange-ink" />
            <span className="text-slate-400">TRACK:</span>
            <span className="font-bold text-orange-ink">{weather.track_temp_celsius}°C</span>
          </div>
        )}

        {weather?.humidity_percent != null && (
          <div className="flex items-center gap-1.5">
            <Droplets className="w-4 h-4 text-info" />
            <span className="text-slate-400">HUM:</span>
            <span className="font-bold text-slate-200">{weather.humidity_percent}%</span>
          </div>
        )}

        {weather?.wind_speed_ms != null && (
          <div className="flex items-center gap-1.5">
            <Wind className="w-4 h-4 text-slate-400" />
            <span className="text-slate-400">WIND:</span>
            <span className="font-bold text-slate-200">{weather.wind_speed_ms} m/s</span>
          </div>
        )}
      </div>
    </div>
  );
};
