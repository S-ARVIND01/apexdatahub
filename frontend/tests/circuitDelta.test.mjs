import assert from 'node:assert/strict';
import test from 'node:test';
import { circuitDelta } from '../src/lib/circuitDelta.ts';

const trace = (points) => points.map(([distance, time]) => ({ distance, time }));

test('local gain can occur while the comparison is still behind', () => {
  const cmp = circuitDelta(
    trace([[0, 0], [50, 1], [100, 2], [150, 3], [200, 4]]),
    trace([[0, 3], [50, 4.5], [100, 6], [150, 6.8], [200, 7.5]]),
  );
  assert.equal(cmp.deltaAt(0), 0);
  assert.equal(cmp.sectionAt(50), 1);
  assert.ok(Math.abs(cmp.deltaAt(175) - 0.65) < 1e-9);
  assert.equal(cmp.sectionAt(150), -0.5);
});

test('missing intervals and tails are not extrapolated', () => {
  const cmp = circuitDelta(
    trace([[0, 0], [50, 1], [100, 2], [150, 3], [200, 4], [250, 5]]),
    trace([[20, 1], [70, 2], [160, 4], [210, 5]]),
  );
  assert.equal(cmp.deltaAt(0), null);
  assert.equal(cmp.deltaAt(20), 0);
  assert.equal(cmp.deltaAt(100), null);
  assert.equal(cmp.sectionAt(50), null);
  assert.equal(cmp.deltaAt(250), null);
  assert.ok(cmp.rows.some(({ distance, value }) => distance === 115 && value === null));
  assert.equal(circuitDelta([], []).hasData, false);
});

