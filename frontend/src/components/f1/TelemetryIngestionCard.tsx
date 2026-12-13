import React, { useState, useEffect, useCallback } from 'react';
import { f1Api } from '../../lib/api';
import type { TelemetryStatus } from '../../types/f1';
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  Download,
  Loader2,
  RefreshCw,
  Terminal,
  Zap,
} from 'lucide-react';

interface Props {
  raceId: string;
  raceName: string;
  featureName?: string; // e.g. "Lap Telemetry", "Circuit Racing Line", "Full Race Replay"
  requires?: 'trace' | 'position' | 'replay';
  onIngested?: () => void;
}

export const TelemetryIngestionCard: React.FC<Props> = ({
  raceId,
  raceName,
  featureName = 'Telemetry & Replay',
  requires = 'trace',
  onIngested,
}) => {
  const [status, setStatus] = useState<TelemetryStatus | null>(null);
  const [statusError, setStatusError] = useState<string | null>(null);
  const [initialLoading, setInitialLoading] = useState(true);
  const [triggering, setTriggering] = useState(false);
  // When true, a useEffect below runs a 2.5-second poll loop.
  const [isPolling, setIsPolling] = useState(false);
  const [showCliHint, setShowCliHint] = useState(false);

  // Parse season and race slug from raceId (e.g. "2024_16_monza" → "2024", "monza")
  const parts = raceId.split('_');
  const season = parts[0] || '2024';
  const raceSlug = parts.slice(2).join('_') || parts[1] || 'race';

  const featureReady = useCallback((value: TelemetryStatus | null) => {
    if (requires === 'replay') return value?.coverage === 'full_replay';
    if (requires === 'position') return (value?.position_driver_count ?? 0) > 0;
    return value?.is_ingested === true;
  }, [requires]);

  // ── Initial status check ──────────────────────────────────────────────────
  useEffect(() => {
    let cancelled = false;
    setStatus(null);
    setStatusError(null);
    setInitialLoading(true);
    setIsPolling(false);
    setTriggering(false);

    f1Api
      .getTelemetryStatus(raceId)
      .then((res) => {
        if (cancelled) return;
        setStatus(res);
        // Resume polling if server was mid-ingestion when we loaded
        if (res.status === 'running') setIsPolling(true);
      })
      .catch((err) => {
        if (cancelled) return;
        // Backend not restarted or unreachable — show ingest button anyway.
        const msg = err instanceof Error ? err.message : 'Could not reach backend';
        setStatusError(msg);
        setStatus({
          race_id: raceId,
          is_ingested: false,
          driver_count: 0,
          lap_count: 0,
          status: 'not_ingested',
          message: 'Status check failed — backend may need a restart.',
          error: null,
        });
      })
      .finally(() => {
        if (!cancelled) setInitialLoading(false);
      });

    return () => { cancelled = true; };
  }, [raceId]);

  // ── Polling loop — only active while isPolling=true ───────────────────────
  // Fully self-contained: starts/stops via state, captures raceId at run time.
  useEffect(() => {
    if (!isPolling) return;

    let cancelled = false;
    const id = window.setInterval(async () => {
      try {
        const res = await f1Api.getTelemetryStatus(raceId);
        if (cancelled) return;
        setStatus(res);

        if (res.status !== 'running') {
          setIsPolling(false);
          setTriggering(false);
          if (featureReady(res)) onIngested?.();
        }
      } catch {
        // Network blip — keep polling silently
      }
    }, 2500);

    return () => {
      cancelled = true;
      window.clearInterval(id);
    };
  }, [isPolling, raceId, onIngested, featureReady]);

  // ── Trigger ingestion ─────────────────────────────────────────────────────
  const handleTriggerIngest = useCallback(async () => {
    try {
      setTriggering(true);
      setStatusError(null);
      const res = await f1Api.triggerTelemetryIngest(raceId);
      setStatus(res);
      setIsPolling(true); // kick off the poll loop
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to trigger ingestion';
      setStatus({
        race_id: raceId,
        is_ingested: false,
        driver_count: 0,
        lap_count: 0,
        status: 'failed',
        error: msg,
        message: 'Could not trigger background ingestion.',
      });
      setTriggering(false);
    }
  }, [raceId]);

  // ── Derived display state ─────────────────────────────────────────────────
  const isRunning = isPolling || triggering || status?.status === 'running';
  const isFailed  = !isRunning && status?.status === 'failed';
  const isReady   = !isRunning && !isFailed && featureReady(status);

  // ── Ready banner ──────────────────────────────────────────────────────────
  if (isReady) {
    return (
      <div className="bg-emerald-500/10 border border-emerald-500/30 rounded-2xl p-6 text-positive shadow-xl flex items-center justify-between">
        <div className="flex items-center gap-3">
          <CheckCircle2 className="w-6 h-6 text-positive flex-shrink-0" />
          <div>
            <h3 className="font-bold text-ink text-base">{featureName} Ready</h3>
            <p className="text-xs font-mono text-positive/80">
              {status?.message || 'Stored data is available.'}
            </p>
          </div>
        </div>
        {onIngested && (
          <button
            onClick={onIngested}
            className="flex items-center gap-1.5 px-4 py-2 bg-emerald-700 hover:bg-emerald-800 text-on-accent rounded-lg text-xs font-mono font-bold transition shadow"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Load Data
          </button>
        )}
      </div>
    );
  }

  // ── Main card ─────────────────────────────────────────────────────────────
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 sm:p-8 shadow-2xl space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-6">
        <div className="space-y-3">
          <div className="flex items-center gap-2">
            <span className="font-mono text-[11px] font-bold text-amber-ink bg-amber-500/10 px-2.5 py-1 rounded-md border border-amber-500/30 uppercase tracking-wider flex items-center gap-1.5">
              <Zap className="w-3.5 h-3.5" />
              On-Demand Ingestion
            </span>
            <span className="text-xs font-mono text-slate-400">{raceName || raceId}</span>
          </div>

          <h2 className="text-xl sm:text-2xl font-black text-ink tracking-tight uppercase flex items-center gap-3">
            <Activity className="w-6 h-6 text-negative" />
            {featureName} Coverage Incomplete
          </h2>

          <p className="text-sm text-slate-300 max-w-2xl leading-relaxed">
            {status?.message ?? 'Checking locally stored data.'}
            {requires === 'position' && status?.coverage === 'partial' && ' Circuit maps require position coordinates.'}
          </p>
        </div>

        <div className="flex-shrink-0">
          <button
            onClick={handleTriggerIngest}
            disabled={isRunning || initialLoading}
            className={`flex items-center gap-2.5 px-5 py-3 rounded-xl font-mono text-xs font-bold transition-all shadow-lg ${
              isRunning || initialLoading
                ? 'bg-slate-800 text-slate-400 border border-slate-700 cursor-not-allowed'
                : 'bg-red-700 hover:bg-red-800 text-on-accent'
            }`}
          >
            {isRunning ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin text-negative" />
                <span>Ingesting Telemetry...</span>
              </>
            ) : initialLoading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin text-slate-500" />
                <span>Checking status...</span>
              </>
            ) : (
              <>
                <Download className="w-4 h-4" />
                <span>Ingest Telemetry for GP</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Running feedback banner */}
      {isRunning && (
        <div className="bg-red-500/10 border border-red-500/20 rounded-xl p-4 flex items-center gap-4 animate-pulse text-negative text-xs font-mono">
          <Loader2 className="w-5 h-5 animate-spin flex-shrink-0 text-negative" />
          <div className="flex-1 space-y-1">
            <div className="font-bold text-ink text-sm">
              Downloading and processing race telemetry...
            </div>
            <div className="text-slate-400">
              {status?.message || 'Extracting car telemetry & position channels across all drivers (~15–30s).'}
            </div>
          </div>
        </div>
      )}

      {/* Failure banner */}
      {isFailed && (
        <div className="bg-rose-500/10 border border-rose-500/30 rounded-xl p-4 text-negative text-xs font-mono flex items-start gap-3">
          <AlertCircle className="w-5 h-5 flex-shrink-0 mt-0.5" />
          <div className="space-y-1 flex-1">
            <span className="font-bold text-sm block">Ingestion Failed</span>
            <span>{status?.error || status?.message || 'An error occurred while fetching telemetry.'}</span>
          </div>
          <button
            onClick={handleTriggerIngest}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-rose-500/20 hover:bg-rose-500/30 rounded-lg text-xs font-bold transition text-negative"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Retry
          </button>
        </div>
      )}

      {/* Backend offline notice */}
      {statusError && !isRunning && (
        <div className="bg-amber-500/10 border border-amber-500/20 rounded-xl p-3 flex items-center gap-3 text-amber-ink text-xs font-mono">
          <AlertCircle className="w-4 h-4 flex-shrink-0 text-amber-ink" />
          <span>
            <span className="font-bold text-amber-ink">Backend status check failed.</span>{' '}
            Restart the server with <code className="text-positive">python run.py --reload</code>, then try ingesting.
          </span>
        </div>
      )}

      {/* Developer CLI dropdown */}
      <div className="pt-2 border-t border-slate-800/80">
        <button
          onClick={() => setShowCliHint(!showCliHint)}
          className="text-[11px] font-mono text-slate-500 hover:text-slate-400 flex items-center gap-1.5 transition"
        >
          <Terminal className="w-3 h-3" />
          {showCliHint ? 'Hide CLI alternative' : 'Show terminal command alternative'}
        </button>

        {showCliHint && (
          <div className="mt-3 bg-slate-950/80 border border-slate-800 rounded-xl p-3 font-mono text-xs text-slate-300 space-y-1.5">
            <span className="text-[10px] uppercase text-slate-500 font-bold block">
              Terminal Command
            </span>
            <pre className="overflow-x-auto text-positive select-all py-1">
              python run_ingest.py --season {season} --race {raceSlug} --all-drivers
            </pre>
          </div>
        )}
      </div>
    </div>
  );
};
