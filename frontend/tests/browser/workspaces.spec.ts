import { expect, test } from '@playwright/test';

test('workspaces open through desktop and mobile navigation without page overflow', async ({ page }, testInfo) => {
  test.setTimeout(60_000);
  await page.goto('/');
  await expect(page.getByRole('combobox', { name: 'Grand Prix' })).toBeEnabled();

  await page.getByRole('combobox', { name: 'Grand Prix' }).selectOption('2024_99_replay_fixture');

  const views = [
    ['Race Calendar', 'Race Calendar'],
    ['Race Overview', 'Synthetic Replay Grand Prix'],
    ['Race Pace', 'Race Pace & Strategy'],
    ['Advanced Analytics', 'Advanced Analytics'],
    ['Compare & Records', 'Compare & Records'],
    ['Telemetry', 'Lap Telemetry Lab'],
    ['Circuit', /Circuit|Autodromo/],
    ['Replay', 'Full-race replay'],
    ['Standings', 'Championship standings'],
    ['Drivers', /Drivers/],
    ['Teams', /Teams/],
    ['Home', 'Explore Formula 1 race history'],
  ] as const;

  for (const width of [1920, 1440, 1280, 1024, 768, 390]) {
    await page.setViewportSize({ width, height: 900 });
    for (const [label, title] of (width === 1440 || width === 390 ? views : [views[11]])) {
      if (width < 1000) await page.getByRole('button', { name: 'Open navigation' }).click();
      await page.getByRole('navigation', { name: 'Primary navigation' }).getByRole('button', { name: label, exact: true }).click();
      await expect(page.getByRole('heading', { level: 1, name: title })).toBeVisible();
      await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth),
        { message: `${label} fits at ${width}px` }).toBeLessThanOrEqual(width);
      if (label === 'Home' || (label === 'Race Overview' && width === 390)) {
        await page.screenshot({ path: testInfo.outputPath(`${label}-${width}.png`) });
      }
    }
  }
  await page.getByRole('combobox', { name: 'Grand Prix' }).selectOption('2024_16_monza');
  await page.getByRole('button', { name: 'Open navigation' }).click();
  await page.getByRole('navigation').getByRole('button', { name: 'Race Overview', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Italian Grand Prix' })).toBeVisible();
  const overviewOverflow = await page.evaluate(() => {
    const width = document.documentElement.clientWidth;
    return [...document.querySelectorAll('main *')].filter((element) =>
      element.getBoundingClientRect().right > width + 1
      && !element.closest('.timing-scroll, .strategy-scroll, .overflow-x-auto'),
    ).slice(0, 8).map((element) => `${element.tagName} ${element.getAttribute('class')}`);
  });
  await page.screenshot({ path: testInfo.outputPath('Monza-390.png') });
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth),
    { message: `Monza overview overflows at: ${overviewOverflow.join(', ')}` }).toBeLessThanOrEqual(390);
  await page.getByRole('button', { name: 'Open navigation' }).focus();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('dialog', { name: 'Navigation' })).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('button', { name: 'Open navigation' })).toBeFocused();

  await page.setViewportSize({ width: 1440, height: 900 });
  await page.getByRole('button', { name: 'Collapse sidebar' }).click();
  await expect(page.getByRole('button', { name: 'Expand sidebar' })).toBeVisible();
});

test('stored laps support comparison, channel inspection and circuit mapping', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('combobox', { name: 'Grand Prix' }).selectOption('2024_99_replay_fixture');
  const navigation = page.getByRole('navigation', { name: 'Primary navigation' });
  await navigation.getByRole('button', { name: 'Telemetry', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Lap Telemetry Lab' })).toBeVisible();
  await expect(page.getByText('Max speed', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Compare', exact: true }).click();
  const referenceLap = page.getByRole('combobox', { name: 'Lap', exact: true });
  const compareLap = page.getByRole('combobox', { name: 'Compare lap', exact: true });
  await expect(referenceLap).toHaveValue('2');
  await expect(compareLap).toHaveValue('2');
  await expect(page.getByRole('heading', { name: /Cumulative time delta/ })).toBeVisible();

  await referenceLap.selectOption('1');
  await compareLap.selectOption('1');
  await expect(referenceLap).toHaveValue('1');
  await expect(compareLap).toHaveValue('1');
  await expect(page.getByRole('heading', { name: /Cumulative time delta/ })).toBeVisible();
  const speed = page.getByRole('region', { name: /Speed - LEC L/ }).locator('.recharts-surface').first();
  await speed.hover({ position: { x: 110, y: 70 } });
  await expect(page.getByRole('region', { name: 'Throttle / Brake' }).locator('.recharts-tooltip-cursor')).toHaveAttribute('d', /^M/);

  await page.getByRole('combobox', { name: 'Driver', exact: true }).selectOption('lando_norris');
  await expect(page.getByRole('combobox', { name: 'Compare driver', exact: true })).toHaveValue('charles_leclerc');
  await expect(referenceLap).toHaveValue('2');
  await expect(compareLap).toHaveValue('2');

  await navigation.getByRole('button', { name: 'Circuit', exact: true }).click();
  await expect(page.locator('svg.track-viewport')).toBeVisible();
});

test('themes follow the system on first visit and persist across analytics workspaces', async ({ page }, testInfo) => {
  await page.emulateMedia({ colorScheme: 'dark' });
  await page.goto('/');
  const root = page.locator('html');
  const toggleToLight = page.getByRole('button', { name: 'Switch to light mode' });
  const toggleToDark = page.getByRole('button', { name: 'Switch to dark mode' });
  await expect(root).toHaveAttribute('data-theme', 'dark');
  await expect(page.locator('body')).toHaveCSS('background-size', '22px 22px');
  await expect(page.getByRole('combobox', { name: 'Grand Prix' })).toBeEnabled();
  await page.screenshot({ path: testInfo.outputPath('dark-home.png') });

  await toggleToLight.click();
  await expect(root).toHaveAttribute('data-theme', 'light');
  await expect(page.locator('body')).toHaveCSS('background-color', 'rgb(243, 243, 239)');
  await page.reload();
  await expect(root).toHaveAttribute('data-theme', 'light');
  await expect(toggleToDark).toBeVisible();
  await expect(page.getByRole('combobox', { name: 'Grand Prix' })).toBeEnabled();
  await page.screenshot({ path: testInfo.outputPath('light-home.png') });

  const nav = page.getByRole('navigation', { name: 'Primary navigation' });
  await nav.getByRole('button', { name: 'Telemetry', exact: true }).click();
  const speed = page.getByRole('region', { name: /Speed - LEC L/ });
  const axis = speed.locator('.recharts-cartesian-axis-tick-value').first();
  await expect(axis).toHaveCSS('fill', 'rgb(98, 100, 93)');
  await speed.locator('.recharts-surface').first().hover({ position: { x: 110, y: 70 } });
  await expect(speed.locator('.recharts-default-tooltip')).toHaveCSS('background-color', 'rgb(250, 250, 248)');
  await page.screenshot({ path: testInfo.outputPath('light-telemetry.png') });
  await toggleToDark.click();
  await expect(axis).toHaveCSS('fill', 'rgb(160, 163, 151)');
  await speed.locator('.recharts-surface').first().hover({ position: { x: 110, y: 70 } });
  await expect(speed.locator('.recharts-default-tooltip')).toHaveCSS('background-color', 'rgb(24, 25, 22)');
  await page.screenshot({ path: testInfo.outputPath('dark-telemetry.png') });
  await toggleToLight.click();

  await nav.getByRole('button', { name: 'Circuit', exact: true }).click();
  const circuit = page.getByRole('img', { name: /Circuit racing line/ });
  await expect(circuit).toHaveCSS('background-color', 'rgb(243, 243, 239)');
  await page.screenshot({ path: testInfo.outputPath('light-circuit.png') });
  await nav.getByRole('button', { name: 'Replay', exact: true }).click();
  const map = page.getByRole('img', { name: /Animated race replay/ });
  await expect(map).toHaveCSS('background-color', 'rgb(243, 243, 239)');

  await page.setViewportSize({ width: 390, height: 844 });
  await toggleToDark.click();
  await expect(map).toHaveCSS('background-color', 'rgb(18, 19, 16)');
  await expect(page.getByRole('combobox', { name: 'Grand Prix' })).toBeVisible();
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await page.screenshot({ path: testInfo.outputPath('dark-mobile-replay.png') });
});
