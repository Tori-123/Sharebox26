import assert from 'node:assert/strict';
import { test } from 'node:test';
import { createBench } from './bench.mjs';

function setup() {
  let milliseconds = 0;
  const config = { mode: 'physical', deviceId: 'esp32', channels: [2, 5, 7], now: () => milliseconds };
  const bench = createBench(config);
  const request = { id: 'request', channel: 2, instanceId: bench.snapshot().instanceId, confirmed: true };
  const boot = { bootId: 'boot-1' };
  const result = { ...boot, id: 'request', channel: 2, status: 'controller_ack', doorState: 'unknown' };
  return { bench, config, request, boot, result, advance: amount => { milliseconds += amount; } };
}

test('physical confirmation and channel allowlist precede dispatch', () => {
  const { bench, boot, request } = setup();
  assert.throws(() => bench.enqueue(request), /offline/);
  bench.poll(boot);
  assert.throws(() => bench.enqueue({ ...request, channel: 1 }), /invalid_channel/);
  assert.throws(() => bench.enqueue({ ...request, confirmed: false }), /confirmation_required/);
  assert.equal(bench.enqueue(request).status, 'queued');
  assert.equal(bench.enqueue(request).id, 'request');
  assert.throws(() => bench.enqueue({ ...request, id: 'another', channel: 5 }), /busy/);
  assert.throws(() => bench.enqueue({ ...request, channel: 5 }), /request_conflict/);
  assert.deepEqual(bench.poll(boot), {
    command: { id: 'request', action: 'unlock', channel: 2, ttlMs: 5000 },
  });
  assert.deepEqual(bench.poll(boot), { command: null });
});

test('receipt distinguishes controller acknowledgement from an open door', () => {
  const { bench, boot, request, result } = setup();
  bench.poll(boot);
  bench.enqueue(request);
  bench.poll(boot);
  assert.throws(() => bench.result({ ...result, channel: 5 }), /stale_result/);
  assert.throws(() => bench.result({ ...result, status: 'door_open_confirmed' }), /invalid_result/);
  assert.deepEqual(bench.result(result), { accepted: true });
  assert.deepEqual(bench.result(result), { accepted: true });
  assert.equal(bench.snapshot().history[0].status, 'controller_ack');
  assert.equal(bench.snapshot().history[0].doorState, 'unknown');
});

test('queued requests expire without reaching the device', () => {
  const { bench, boot, request, advance } = setup();
  bench.poll(boot);
  bench.enqueue(request);
  advance(2500);
  assert.equal(bench.snapshot().online, true);
  advance(2500);
  assert.deepEqual(bench.poll(boot), { command: null });
  assert.equal(bench.snapshot().history[0].status, 'expired');
});

test('timeout with live heartbeats requires inspection and rejects a late receipt', () => {
  const { bench, boot, request, result, advance } = setup();
  bench.poll(boot);
  bench.enqueue(request);
  bench.poll(boot);
  for (let count = 0; count < 4; count++) {
    advance(2000);
    assert.deepEqual(bench.poll(boot), { command: null });
  }
  assert.equal(bench.snapshot().history[0].status, 'unknown');
  assert.throws(() => bench.result(result), /stale_result/);
  const next = { ...request, id: 'next' };
  assert.throws(() => bench.enqueue(next), /inspection_required/);
  assert.equal(bench.enqueue({ ...next, checkedId: request.id }).status, 'queued');
});

test('device and server restarts invalidate in-flight work', () => {
  const { bench, config, boot, request, result } = setup();
  bench.poll(boot);
  bench.enqueue(request);
  bench.poll(boot);
  assert.deepEqual(bench.poll({ bootId: 'boot-2' }), { command: null });
  assert.equal(bench.snapshot().history[0].reason, 'device_restarted');
  assert.throws(() => bench.poll(boot), /old_boot/);
  assert.throws(() => bench.result(result), /stale_result/);

  const restarted = createBench(config);
  assert.deepEqual(restarted.poll(boot), { command: null });
  assert.throws(() => restarted.enqueue(request), /service_restarted/);
  assert.throws(() => restarted.result(result), /stale_result/);
});

test('disconnect after dispatch leaves the result unknown and never replays it', () => {
  const { bench, boot, request, result, advance } = setup();
  bench.poll(boot);
  bench.enqueue(request);
  bench.poll(boot);
  advance(3500);
  assert.equal(bench.snapshot().online, false);
  assert.equal(bench.snapshot().history[0].status, 'unknown');
  assert.deepEqual(bench.poll(boot), { command: null });
  assert.throws(() => bench.result(result), /stale_result/);
});

test('each configured lock dispatches and records its own channel', () => {
  const { bench, boot, request, result } = setup();
  bench.poll(boot);
  for (const channel of [2, 5, 7]) {
    const id = `request-${channel}`;
    bench.enqueue({ ...request, id, channel });
    assert.equal(bench.poll(boot).command.channel, channel);
    bench.result({ ...result, id, channel });
  }
  assert.deepEqual(bench.snapshot().history.map(operation => operation.channel), [7, 5, 2]);
});

test('maintenance cancels a queued operation if it starts before the device polls', () => {
  const { config, boot } = setup();
  let allowed = [2, 5, 7];
  const bench = createBench({ ...config, allowed: () => allowed });
  bench.poll(boot);
  const { instanceId } = bench.snapshot();
  bench.enqueue({ instanceId, id: 'queued', channel: 2, confirmed: true });
  allowed = [5, 7];
  assert.deepEqual(bench.poll(boot), { command: null });
  assert.deepEqual(bench.snapshot().enabledChannels, [5, 7]);
  assert.equal(bench.snapshot().history[0].reason, 'maintenance');
  assert.throws(() => bench.enqueue({ instanceId, id: 'new', channel: 2, confirmed: true }), /maintenance/);
});
