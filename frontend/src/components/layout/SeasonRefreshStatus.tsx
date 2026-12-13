import { useEffect, useState } from 'react';
import { f1Api } from '../../lib/api';

const formatTimestamp = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' });

export function SeasonRefreshStatus() {
  const [status, setStatus] = useState<Awaited<ReturnType<typeof f1Api.getSeasonRefreshStatus>>>();

  useEffect(() => {
    let active = true;
    async function check() {
      try {
        const data = await f1Api.getSeasonRefreshStatus();
        if (active) setStatus(data);
      } catch {
        // Preserve the last displayed status if the API is temporarily unreachable.
      }
    }
    void check();
    const timer = window.setInterval(check, 60_000);
    return () => { active = false; window.clearInterval(timer); };
  }, []);

  if (!status) return null;
  const last = status.last_success_at
    ? `${status.last_success_year} data refreshed ${formatTimestamp.format(new Date(status.last_success_at))}`
    : 'No successful automatic season refresh yet';
  return <p role="status">
    {last}
    {status.status === 'running' && ' · Refresh in progress'}
    {status.status === 'failed' && ' · Latest refresh failed. Showing stored data.'}
  </p>;
}
