import { defineConfig } from '@playwright/test';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const data = mkdtempSync(join(tmpdir(), 'apex-replay-smoke-'));
const frontend = fileURLToPath(new URL('.', import.meta.url));
const root = fileURLToPath(new URL('..', import.meta.url));
const api = 'http://127.0.0.1:18191';
const app = 'http://127.0.0.1:18192';

export default defineConfig({
  testDir: './tests/browser',
  use: { baseURL: app, browserName: 'chromium', viewport: { width: 1440, height: 900 } },
  webServer: [
    {
      command: 'python -m backend.tests.seed_replay_fixture && python run.py --port 18191',
      cwd: root,
      url: `${api}/api/v1/health`,
      env: {
        DB_PATH: join(data, 'smoke.duckdb'),
        PARQUET_DIR: join(data, 'parquet'),
        SEASON_REFRESH_ENABLED: 'false',
      },
    },
    {
      command: 'npm run preview -- --host 127.0.0.1 --port 18192 --strictPort',
      cwd: frontend,
      url: app,
      env: { VITE_PROXY_TARGET: api },
    },
  ],
});
