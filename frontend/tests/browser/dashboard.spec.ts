import { expect, test } from '@playwright/test';

test('browse a seeded race and play a stored replay', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('heading', { name: 'Explore Formula 1 race history' }).waitFor();
  const grandPrix = page.getByRole('combobox', { name: 'Grand Prix' });
  await expect(grandPrix).toHaveValue('2024_99_replay_fixture');
  await grandPrix.selectOption('2024_12_silverstone');
  await page.getByRole('button', { name: 'Open British Grand Prix' }).click();
  await expect(page.getByRole('heading', { name: 'British Grand Prix' })).toBeVisible();
  await expect(page.getByText('Lewis Hamilton', { exact: true }).first()).toBeVisible();

  await page.getByRole('combobox', { name: 'Grand Prix' }).selectOption('2024_99_replay_fixture');
  await expect(page.getByRole('heading', { name: 'Synthetic Replay Grand Prix' })).toBeVisible();
  await page.getByRole('button', { name: 'Replay', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Full-race replay' })).toBeVisible();
  await page.getByRole('button', { name: 'Play replay' }).click();
  await page.getByRole('button', { name: 'Pause replay' }).click();
  await expect(page.getByRole('button', { name: 'Play replay' })).toBeVisible();
});

test('telemetry downloads only the selected driver and reuses saved traces', async ({ page }) => {
  const race = '2024_99_replay_fixture';
  const endpoint = `/api/v1/races/${race}/telemetry`;
  let ready = false;
  let starts = 0;

  await page.route((url) => url.pathname === `${endpoint}/ingest`, async (route) => {
    expect(route.request().method()).toBe('POST');
    expect(new URL(route.request().url()).searchParams.get('driver_id')).toBe('charles_leclerc');
    if (ready) {
      await route.continue();
      return;
    }
    starts += 1;
    await route.fulfill({ json: { status: 'running', is_ingested: false } });
  });
  await page.route((url) => url.pathname === `${endpoint}/status` && url.searchParams.has('driver_id'), async (route) => {
    expect(new URL(route.request().url()).searchParams.get('driver_id')).toBe('charles_leclerc');
    ready = true;
    await route.fulfill({ json: { status: 'ready', is_ingested: true } });
  });

  await page.goto('/');
  await page.getByRole('combobox', { name: 'Grand Prix' }).selectOption(race);
  await page.getByRole('button', { name: 'Telemetry', exact: true }).click();
  await expect(page.getByText('Fetching selected driver telemetry…')).toBeVisible();
  await expect(page.getByRole('option', { name: 'NOR - Lando Norris' })).toBeAttached();
  await expect(page.getByText('Max speed', { exact: true })).toBeVisible();
  expect(starts).toBe(1);

  await page.getByRole('button', { name: 'Replay', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Full-race replay' })).toBeVisible();
  await page.getByRole('button', { name: 'Telemetry', exact: true }).click();
  await expect(page.getByText('Max speed', { exact: true })).toBeVisible();
  expect(starts).toBe(1);
});
