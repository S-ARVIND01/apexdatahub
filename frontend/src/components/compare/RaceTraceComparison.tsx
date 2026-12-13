import { useEffect, useState } from 'react';
import { f1Api } from '../../lib/api';
import { crossRaceChannelRows, formatLapTime } from '../../lib/telemetry';
import type { RacePace, RaceSummary, TelemetryDriver, TelemetryLapList, TelemetryTrace } from '../../types/f1';
import { TelemetryChannelChart } from '../telemetry/TelemetryChannelChart';
import { TyreBadge } from '../f1/TyreBadge';

const CONTROL = 'rounded border border-slate-600 bg-slate-950 px-2 py-1 text-sm';
const CHANNELS = {
  speed: ['Speed', 'km/h'], throttle: ['Throttle', '%'], brake: ['Brake', '%'],
  rpm: ['RPM', 'rpm'], gear: ['Gear', ''], drs: ['DRS', ''],
} as const;

function useTrace(race: RaceSummary) {
  const [data, setData] = useState<{ pace: RacePace | null; telemetry: TelemetryDriver[] | null }>();
  const [driverId, setDriverId] = useState('');
  const [lapList, setLapList] = useState<{ driver: string; data: TelemetryLapList | null }>();
  const [lapNumber, setLapNumber] = useState<number>();
  const [outcome, setOutcome] = useState<{ key: string; trace: TelemetryTrace | null }>();
  const pace = data?.pace?.drivers.find((driver) => driver.driver_id === driverId);
  const telemetry = data?.telemetry?.find((driver) => driver.driver_id === driverId);
  const laps = lapList?.driver === driverId ? lapList.data : undefined;
  const key = `${driverId}:${lapNumber}`;
  const trace = outcome?.key === key ? outcome.trace : undefined;
  const options = new Map<string, string>(data?.pace?.drivers.map((driver) => [driver.driver_id, driver.name]));
  for (const driver of data?.telemetry ?? []) options.set(driver.driver_id, driver.driver_name);

  useEffect(() => {
    let active = true;
    Promise.all([
      f1Api.getRacePace(race.race_id).catch(() => null),
      f1Api.getTelemetryDrivers(race.race_id).catch(() => null),
    ]).then(([paceData, telemetryData]) => {
      if (!active) return;
      setData({ pace: paceData, telemetry: telemetryData });
      const ids = [...(paceData?.drivers ?? []), ...(telemetryData ?? [])].map((driver) => driver.driver_id);
      setDriverId(race.winner && ids.includes(race.winner.driver_id) ? race.winner.driver_id : ids[0] ?? '');
    });
    return () => { active = false; };
  }, [race]);
  useEffect(() => {
    if (!telemetry) return;
    let active = true;
    f1Api.getTelemetryLaps(race.race_id, driverId).then((list) => {
      if (!active) return;
      const available = list.laps.filter((lap) => lap.has_telemetry);
      setLapNumber((available.find((lap) => lap.is_valid) ?? available[0])?.lap_number);
      setLapList({ driver: driverId, data: list });
    }).catch(() => { if (active) setLapList({ driver: driverId, data: null }); });
    return () => { active = false; };
  }, [race.race_id, driverId, telemetry]);
  useEffect(() => {
    if (!telemetry || lapNumber == null) return;
    let active = true;
    f1Api.getTelemetryTrace(race.race_id, driverId, lapNumber).then((traceData) => {
      if (active) setOutcome({ key, trace: traceData });
    }).catch(() => { if (active) setOutcome({ key, trace: null }); });
    return () => { active = false; };
  }, [race.race_id, driverId, lapNumber, key, telemetry]);

  return {
    data, pace, trace, options, driverId, lapNumber, laps,
    selectDriver: (driver: string) => { setDriverId(driver); setLapNumber(undefined); setLapList(undefined); },
    selectLap: setLapNumber,
    telemetryMessage: !data ? 'Loading data…' : data.telemetry == null ? 'Telemetry availability could not be checked.'
      : !telemetry ? 'No stored trace for this selection.' : laps === null || trace === null ? 'Telemetry could not be loaded.'
        : !laps || (lapNumber != null && !trace) ? 'Loading telemetry…' : '',
  };
}

export function RaceTraceComparison({ left, right }: { left: RaceSummary; right: RaceSummary }) {
  const a = useTrace(left);
  const b = useTrace(right);
  const [channel, setChannel] = useState<keyof typeof CHANNELS>('speed');
  const selections = [
    { name: 'Reference', race: left, state: a, color: '#38bdf8' },
    { name: 'Comparison', race: right, state: b, color: '#fb923c' },
  ];
  const series = selections.map(({ name, race, state, color }, index) => ({
    key: index === 0 ? 'a' : 'b', label: `${name} · ${state.options.get(state.driverId) ?? race.race_name}`, color,
  }));
  const sameCircuit = !!left.circuit?.circuit_id && left.circuit.circuit_id === right.circuit?.circuit_id;
  const paceData = [a.pace, b.pace].map((driver) => new Map(driver?.laps.map((lap) => [lap.lap, lap.exclusion == null ? lap.seconds : null])));
  const pace = Array.from({ length: Math.max(left.laps_total, right.laps_total) }, (_, index) => ({
    distance: index + 1, a: paceData[0].get(index + 1) ?? null, b: paceData[1].get(index + 1) ?? null,
  }));
  const traces = a.trace && b.trace ? crossRaceChannelRows(a.trace, b.trace, channel, sameCircuit) : [];

  return <div className="space-y-4 rounded-xl border border-slate-800 bg-slate-900 p-4">
    <h2 className="text-lg font-bold">Race pace, stints and telemetry</h2>
    <div className="grid gap-4 sm:grid-cols-2">
      {selections.map(({ name, state }) => <fieldset className="space-y-2 rounded border border-slate-700 p-3" key={name}>
        <legend className="text-sm">{name} lap data</legend>
        <div className="flex flex-wrap gap-2">
          <label className="text-sm">Driver{' '}<select className={CONTROL} value={state.driverId}
            disabled={!state.options.size} onChange={(event) => state.selectDriver(event.target.value)}>
            {!state.options.size && <option value="">Unavailable</option>}
            {[...state.options].map(([id, label]) => <option key={id} value={id}>{label}</option>)}
          </select></label>
          <label className="text-sm">Telemetry lap{' '}<select className={CONTROL} value={state.lapNumber ?? ''}
            disabled={state.lapNumber == null} onChange={(event) => state.selectLap(Number(event.target.value))}>
            {state.lapNumber == null && <option value="">Unavailable</option>}
            {state.laps?.laps.filter((lap) => lap.has_telemetry).map((lap) => <option key={lap.lap_number} value={lap.lap_number}>Lap {lap.lap_number}</option>)}
          </select></label>
        </div>
        {state.telemetryMessage && <p className="text-sm text-slate-400">{state.telemetryMessage}</p>}
        <p className="text-sm text-slate-400">{state.data?.pace == null && state.data ? 'Lap timing could not be loaded.'
          : state.pace ? `${state.pace.laps.filter((lap) => lap.exclusion == null && lap.seconds != null).length} clean race laps` : 'No stored clean pace for this selection.'}</p>
      </fieldset>)}
    </div>
    {pace.some((row) => row.a != null) && pace.some((row) => row.b != null)
      ? <TelemetryChannelChart title="Clean race pace" unit="lap time" xLabel="Race lap"
        data={pace} series={series} format={formatLapTime} syncId="compare-pace" />
      : <p className="text-sm text-slate-400">Clean pace requires lap timing for both drivers.</p>}
    <div className="grid gap-3 sm:grid-cols-2">{selections.map(({ name, state }) => <section key={name}>
      <h3 className="text-sm font-semibold">{name} observed stints</h3>
      {state.pace?.stints.length ? <ul className="divide-y divide-slate-800 text-sm">
        {state.pace.stints.map((stint) => <li key={stint.start_lap} className="flex flex-wrap items-center gap-2 py-2">
          <TyreBadge compound={stint.compound} size="sm" />
          <span>L{stint.start_lap}–{stint.end_lap}</span>
          <span>{stint.clean_laps} clean</span><span className="font-mono">{formatLapTime(stint.average_seconds)}</span>
        </li>)}
      </ul> : <p className="text-sm text-slate-400">Stint data unavailable.</p>}
    </section>)}</div>
    {traces.length > 0 && <>
      <label className="text-sm">Telemetry channel{' '}<select className={CONTROL} value={channel}
        onChange={(event) => setChannel(event.target.value as typeof channel)}>
        {Object.entries(CHANNELS).map(([key, [label]]) => <option key={key} value={key}>{label}</option>)}
      </select></label>
      <p className="text-sm text-slate-400">{sameCircuit ? 'Aligned by recorded distance in metres.' : 'Aligned by percentage of each recorded lap. The circuits have different geometry.'}</p>
      <TelemetryChannelChart title={`${CHANNELS[channel][0]} comparison`} unit={CHANNELS[channel][1]}
        distanceUnit={sameCircuit ? 'm' : '%'} numericDistance data={traces} series={series}
        syncId="compare-race-telemetry" />
    </>}
  </div>;
}
