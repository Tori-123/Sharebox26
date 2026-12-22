import { randomUUID } from 'node:crypto';
import { setTimeout as delay } from 'node:timers/promises';

export function startSimulator({ baseUrl, deviceId, token }) {
  const bootId = randomUUID();
  const controller = new AbortController();
  const { signal } = controller;

  async function send(endpoint, payload) {
    const response = await fetch(`${baseUrl}/v1/devices/${deviceId}/${endpoint}`, {
      method: 'POST',
      signal: AbortSignal.any([signal, AbortSignal.timeout(2000)]),
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
      body: JSON.stringify({ ...payload, bootId }),
    });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    return response.json();
  }

  async function run() {
    while (!signal.aborted) {
      try {
        const sentAt = performance.now();
        const { command } = await send('poll');
        if (command) {
          await delay(350, null, { signal });
          const expired = performance.now() - sentAt >= command.ttlMs;
          await send('results', {
            id: command.id,
            channel: command.channel,
            status: expired ? 'expired' : 'door_open_confirmed',
            doorState: expired ? 'unknown' : 'open',
          });
        }
      } catch (error) {
        if (!signal.aborted) console.error('模拟设备', error.message);
      }
      await delay(500, null, { signal }).catch(() => {});
    }
  }

  void run();
  return () => controller.abort();
}
