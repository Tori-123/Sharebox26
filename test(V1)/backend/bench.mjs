import { randomUUID } from 'node:crypto';
import { performance } from 'node:perf_hooks';

export const identifier = /^[a-zA-Z0-9_-]{1,80}$/;
const resultStates = new Set(['controller_ack', 'door_open_confirmed', 'rejected', 'expired', 'io_error']);
const doorStates = new Set(['unknown', 'open', 'closed']);

export class BenchError extends Error {
  constructor(status, code) {
    super(code);
    this.status = status;
  }
}

export function createBench({
  mode, deviceId, channels, now = () => performance.now(),
  wallTime = () => new Date().toISOString(), log = () => {}, allowed = () => channels,
  onlineMs = 3500, queueMs = 5000, resultMs = 8000,
}) {
  const instanceId = randomUUID();
  const operations = new Map();
  const retiredBoots = new Set();
  let bootId = null;
  let lastSeen = -Infinity;
  let current = null;

  const online = () => now() - lastSeen < onlineMs;
  const pending = () => current && ['queued', 'dispatched'].includes(current.status);
  const view = ({ id, channel, status, doorState, updatedAt, reason }) => ({
    id, channel, status, doorState, updatedAt, reason,
  });

  function update(operation, status, reason = null, doorState = 'unknown') {
    Object.assign(operation, { status, reason, doorState, updatedAt: wallTime() });
    log({ mode, deviceId, ...view(operation) });
  }

  function expire() {
    if (!pending()) return;
    if (!online() || now() >= current.deadline) {
      const reason = online() ? 'timeout' : 'offline';
      update(current, current.status === 'queued' ? 'expired' : 'unknown', reason);
    }
  }

  function snapshot() {
    expire();
    return {
      instanceId, mode, deviceId, channels, enabledChannels: allowed(), online: online(),
      history: [...operations.values()].slice(-20).reverse().map(view),
    };
  }

  function enqueue({ id, channel: requestedChannel, confirmed, checkedId, instanceId: fromInstance }) {
    expire();
    if (fromInstance !== instanceId) throw new BenchError(409, 'service_restarted');
    if (typeof id !== 'string' || !identifier.test(id)) throw new BenchError(400, 'invalid_id');
    if (!channels.includes(requestedChannel)) throw new BenchError(400, 'invalid_channel');
    const prior = operations.get(id);
    if (prior) {
      if (prior.channel !== requestedChannel) throw new BenchError(409, 'request_conflict');
      return view(prior);
    }
    if (mode === 'physical' && confirmed !== true) throw new BenchError(403, 'confirmation_required');
    if (pending()) throw new BenchError(409, 'busy');
    if (!allowed().includes(requestedChannel)) throw new BenchError(409, 'maintenance');
    if (mode === 'physical' && ['unknown', 'io_error'].includes(current?.status) && checkedId !== current.id) {
      throw new BenchError(409, 'inspection_required');
    }
    if (!online()) throw new BenchError(409, 'offline');
    if (operations.size >= 2048) throw new BenchError(503, 'session_full');

    current = { id, channel: requestedChannel, deadline: now() + queueMs };
    operations.set(id, current);
    update(current, 'queued');
    return view(current);
  }

  function poll({ bootId: fromBoot }) {
    if (typeof fromBoot !== 'string' || !identifier.test(fromBoot)) throw new BenchError(400, 'invalid_boot');
    if (retiredBoots.has(fromBoot)) throw new BenchError(409, 'old_boot');
    expire();
    if (bootId && fromBoot !== bootId) {
      retiredBoots.add(bootId);
      if (pending()) update(current, current.status === 'queued' ? 'expired' : 'unknown', 'device_restarted');
    }
    bootId = fromBoot;
    lastSeen = now();

    if (current?.status !== 'queued') return { command: null };
    if (!allowed().includes(current.channel)) {
      update(current, 'rejected', 'maintenance');
      return { command: null };
    }
    const ttlMs = Math.floor(current.deadline - now());
    if (ttlMs <= 0) {
      update(current, 'expired', 'timeout');
      return { command: null };
    }
    current.bootId = bootId;
    current.deadline = now() + resultMs;
    update(current, 'dispatched');
    return { command: { id: current.id, action: 'unlock', channel: current.channel, ttlMs } };
  }

  function result({ id, bootId: fromBoot, channel: fromChannel, status, doorState }) {
    expire();
    if (!resultStates.has(status) || !doorStates.has(doorState) ||
        (status === 'door_open_confirmed' && doorState !== 'open')) {
      throw new BenchError(400, 'invalid_result');
    }
    const operation = operations.get(id);
    if (!bootId || fromBoot !== bootId || operation?.bootId !== bootId || fromChannel !== operation.channel) {
      throw new BenchError(409, 'stale_result');
    }
    if (operation.status === status && operation.doorState === doorState) return { accepted: true };
    if (operation !== current || operation.status !== 'dispatched') throw new BenchError(409, 'stale_result');
    update(operation, status, null, doorState);
    return { accepted: true };
  }

  return { snapshot, enqueue, poll, result };
}
