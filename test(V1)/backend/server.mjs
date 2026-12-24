import { createServer } from 'node:http';
import { readFileSync } from 'node:fs';
import { createHash, randomBytes, timingSafeEqual } from 'node:crypto';
import { isIPv4 } from 'node:net';
import { options } from '../../software/backend/src/config.js';
import { demoStock, doors } from '../../software/backend/src/layout.js';
import { requestHandler } from '../../software/backend/src/server.js';
import { createService } from '../../software/backend/src/service.js';
import { RuleError } from '../../software/backend/src/core.js';
import { BenchError, createBench, identifier } from './bench.mjs';
import { startSimulator } from './simulator.mjs';

const env = process.env;
const mode = env.BENCH_MODE ?? 'simulation';
if (!['simulation', 'physical'].includes(mode)) throw new Error('BENCH_MODE must be simulation or physical');
const physical = mode === 'physical';

function integer(value, name, min, max) {
  const number = Number(value);
  if (!Number.isInteger(number) || number < min || number > max) throw new Error(`Invalid ${name}`);
  return number;
}

const webPort = integer(env.WEB_PORT ?? '3270', 'WEB_PORT', 1024, 65535);
const baseUrl = `http://127.0.0.1:${webPort}`;
const host = `127.0.0.1:${webPort}`;
const deviceId = physical ? env.DEVICE_ID : 'simulator';
const channels = physical
  ? (env.DEVICE_CHANNELS ?? '').split(',').map(value => integer(value.trim(), 'DEVICE_CHANNELS', 1, 65535))
  : [1, 2, 3];
if (physical) {
  if (channels.length < 1 || channels.length > 3 || new Set(channels).size !== channels.length) {
    throw new Error('DEVICE_CHANNELS must specify one to three distinct channels');
  }
} else if (channels.length !== 3 || new Set(channels).size !== 3) {
  throw new Error('DEVICE_CHANNELS must specify three distinct channels');
}
const token = physical ? env.DEVICE_TOKEN : randomBytes(32).toString('hex');
if (!deviceId || !identifier.test(deviceId)) throw new Error('Invalid DEVICE_ID');
if (!token || !/^[a-zA-Z0-9_-]{24,128}$/.test(token)) throw new Error('Invalid DEVICE_TOKEN');
const deviceHost = env.DEVICE_HOST ?? '';
const publicHost = (env.PUBLIC_HOST ?? '').trim();
const publicMode = publicHost.length > 0;
if (publicMode && !/^[a-zA-Z0-9.-]+$/.test(publicHost)) throw new Error('Invalid PUBLIC_HOST');
const lanDevice = physical && isIPv4(deviceHost) && /^(10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[01])\.)/.test(deviceHost);
const devicePort = lanDevice ? integer(env.DEVICE_PORT ?? '3271', 'DEVICE_PORT', 1024, 65535) : null;
if (physical && !publicMode && !lanDevice) {
  throw new Error('DEVICE_HOST must be the private IPv4 address of the test Wi-Fi interface');
}
if (physical && (!env.BENCH_ADMIN_PIN || env.BENCH_ADMIN_PIN.length < 8 || env.BENCH_ADMIN_PIN === '260026')) {
  throw new Error('BENCH_ADMIN_PIN must be a separate operator code of at least 8 characters');
}

const assets = new Map([
  ['/bench/', ['../frontend/index.html', 'text/html; charset=utf-8']],
  ['/app.js', ['../frontend/app.js', 'text/javascript; charset=utf-8']],
  ['/style.css', ['../frontend/style.css', 'text/css; charset=utf-8']],
  ['/assets/cabinet.svg', ['../frontend/cabinet.svg', 'image/svg+xml']],
  ['/website/style.css', ['../../software/frontend/website/style.css', 'text/css; charset=utf-8']],
  ['/website/site.js', ['../../software/frontend/website/site.js', 'text/javascript; charset=utf-8']],
  ['/website/locks.js', ['../../software/frontend/website/locks.js', 'text/javascript; charset=utf-8']],
]);
const digest = value => createHash('sha256').update(value).digest();
const credential = digest(`Bearer ${token}`);
const testCells = ['A01', 'A02', 'T01'].slice(0, channels.length);
const stockSources = ['A01', 'A04', 'T01'];
const businessOptions = options({ SB_DEMO_PIN: physical ? env.BENCH_ADMIN_PIN : undefined });
businessOptions.boxes = businessOptions.boxes.slice(0, 1);
businessOptions.physical = physical;
businessOptions.publicHost = publicHost;
businessOptions.onlineMs = publicMode ? 20000 : 3500;
if (physical) businessOptions.people = [{ id: 'staff', name: '管理员', staff: true }];
businessOptions.doors = testCells.map((id, index) => ({
  ...doors.find(door => door.id === id),
  channel: channels[index],
}));
// Reuse two campus-sale fixtures and one peer-sale fixture for the test cabinet.
businessOptions.demoStock = testCells.map((cell, index) => [
  cell, ...demoStock.find(([originalCell]) => originalCell === stockSources[index]).slice(1),
]);
const testBox = businessOptions.boxes[0].id;
const business = createService(businessOptions);
const bench = createBench({
  mode, deviceId, channels,
  allowed: () => business.availableDoors(testBox, testCells).map(cell => channels[testCells.indexOf(cell)]),
  log: entry => console.log(JSON.stringify(entry)),
  onlineMs: publicMode ? 20000 : 3500,
  queueMs: publicMode ? 20000 : 5000,
  resultMs: publicMode ? 15000 : 8000,
});
const businessRoute = requestHandler(businessOptions, business);
const businessPosts = new Set(['/api/login', '/api/logout', '/api/action', '/api/ops/action']);
const businessGets = new Set(['/api/config', '/api/state', '/api/ops/state']);
const oldWebsite = readFileSync(new URL('../../software/frontend/website/index.html', import.meta.url), 'utf8')
  .replace('26 格校园共享柜', `${testCells.length} 格校园共享柜`)
  .replace('</head>', '<link rel="stylesheet" href="/test-navigation.css"></head>');
const operatorPreview = readFileSync(new URL('../../software/frontend/preview/index.html', import.meta.url), 'utf8')
  .replace('小程序 · 本地模拟', physical ? '小程序 · 实体柜' : '小程序 · 本地模拟')
  .replace('运营端 · 本地模拟', physical ? '管理员 · 实体柜' : '运营端 · 本地模拟')
  .replace('</main>', `<nav><a href="/">商品网站</a> · <a href="/preview/?role=operator">管理员小程序</a>${physical ? '' : ' · <a href="/bench/">三锁测试</a>'}</nav></main>`);
const allowedHosts = new Set([host, `localhost:${webPort}`]);
if (lanDevice) allowedHosts.add(`${deviceHost}:${webPort}`);
if (publicMode) {
  allowedHosts.add(publicHost);
  allowedHosts.add(`${publicHost}:443`);
}
const allowedOrigins = new Set([baseUrl, `http://localhost:${webPort}`]);
if (lanDevice) allowedOrigins.add(`http://${deviceHost}:${webPort}`);
if (publicMode) allowedOrigins.add(`https://${publicHost}`);
let inspectedId = null;
let delayedMove = null;
let delayedAt = 0;
const UNLOCK_DELAY_MS = 3000;
const navStyle = '.admin-entry { white-space: nowrap; color: #4e3bb9; font-size: 13px; }';
const htmlType = 'text/html; charset=utf-8';

function respond(response, status, data, type = 'application/json; charset=utf-8') {
  response.writeHead(status, {
    'Content-Type': type,
    'Cache-Control': 'no-store',
    'X-Content-Type-Options': 'nosniff',
    'Content-Security-Policy': "default-src 'self'; frame-ancestors 'none'; base-uri 'none'",
  });
  response.end(type.startsWith('application/json') ? JSON.stringify(data) : data);
}

async function body(request) {
  if (request.headers['content-type']?.split(';')[0].trim() !== 'application/json') {
    throw new BenchError(415, 'expected_json');
  }
  let bytes = 0;
  const chunks = [];
  for await (const chunk of request.iterator({ destroyOnReturn: false })) {
    bytes += chunk.length;
    if (bytes > 4096) {
      // Finish the HTTP response before closing an oversized upload.
      request.resume();
      throw new BenchError(413, 'body_too_large');
    }
    chunks.push(chunk);
  }
  try {
    const value = JSON.parse(Buffer.concat(chunks));
    if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error();
    return value;
  } catch {
    throw new BenchError(400, 'invalid_json');
  }
}

async function deviceRoute(request, response) {
  const match = /^\/v1\/devices\/([a-zA-Z0-9_-]{1,80})\/(poll|results)$/.exec(request.url);
  if (!match || request.method !== 'POST') throw new BenchError(404, 'not_found');
  if (!timingSafeEqual(digest(request.headers.authorization ?? ''), credential) || match[1] !== deviceId) {
    throw new BenchError(401, 'unauthorized');
  }

  const payload = await body(request);
  if (match[2] === 'poll') business.touch(testBox);
  const result = match[2] === 'poll' ? bench.poll(payload) : bench.result(payload);
  syncPhysical();
  respond(response, 200, result);
}

function latestOperation() {
  return bench.snapshot().history[0] ?? null;
}

function needsInspection() {
  return physical && ['unknown', 'io_error'].includes(latestOperation()?.status);
}

function syncBusinessResult() {
  if (!physical) return;
  const move = business.currentMove(testBox);
  if (!move) return;
  const operation = bench.snapshot().history.find(entry => entry.id === move.id);
  if (!operation) return;
  try {
    if (operation.status === 'door_open_confirmed' && ['sent', 'unknown'].includes(move.state)) {
      business.deviceFeedback(testBox, { id: move.id, cell: move.cell, event: 'open' });
    } else if (['rejected', 'expired'].includes(operation.status) && ['sent', 'unknown'].includes(move.state)) {
      business.deviceFeedback(testBox, { id: move.id, cell: move.cell, event: 'failed' });
    }
  } catch (error) {
    if (!(error instanceof RuleError)) throw error;
  }
}

function dispatchPhysical() {
  if (!physical) return;
  const snapshot = bench.snapshot();
  if (!snapshot.online) return;
  if (['queued', 'dispatched'].includes(latestOperation()?.status)) return;
  const pending = business.pendingMove(testBox);
  if (!pending) {
    delayedMove = null;
    return;
  }
  if (delayedMove !== pending.id) {
    delayedMove = pending.id;
    delayedAt = Date.now() + UNLOCK_DELAY_MS;
  }
  if (Date.now() < delayedAt) return;
  const latest = latestOperation();
  if (needsInspection() && inspectedId !== latest.id) return;
  const channel = channels[testCells.indexOf(pending.cell)];
  if (!channel) {
    try {
      business.claimMove(testBox);
      business.deviceFeedback(testBox, { id: pending.id, cell: pending.cell, event: 'failed' });
    } catch (error) {
      if (!(error instanceof RuleError)) throw error;
    }
    return;
  }
  try {
    const claimed = business.claimMove(testBox);
    if (!claimed) return;
    bench.enqueue({
      id: pending.id,
      channel,
      confirmed: true,
      instanceId: snapshot.instanceId,
      checkedId: needsInspection() ? inspectedId : undefined,
    });
    inspectedId = null;
  } catch (error) {
    try {
      business.deviceFeedback(testBox, { id: pending.id, cell: pending.cell, event: 'failed' });
    } catch (feedbackError) {
      if (!(feedbackError instanceof RuleError)) throw feedbackError;
    }
    if (!(error instanceof BenchError) && !(error instanceof RuleError)) throw error;
  }
}

function syncPhysical() {
  if (!physical) return;
  business.poll();
  syncBusinessResult();
  dispatchPhysical();
}

async function webRoute(request, response) {
  if (!allowedHosts.has(request.headers.host)) throw new BenchError(403, 'invalid_host');
  if (request.url.startsWith('/v1/devices/') && (publicMode || !physical)) return deviceRoute(request, response);
  const { pathname } = new URL(request.url, baseUrl);
  if (request.method === 'GET') {
    if (pathname === '/' || pathname === '/website/') return respond(response, 200, oldWebsite, htmlType);
    if (pathname === '/api/catalog') return respond(response, 200, business.public());
    if (pathname === '/api/bench/state') {
      syncPhysical();
      return respond(response, 200, { ...bench.snapshot(), inspectionRequired: needsInspection() && inspectedId !== latestOperation()?.id });
    }
    if (pathname === '/test-navigation.css') return respond(response, 200, navStyle, 'text/css; charset=utf-8');
    if (pathname === '/preview/') {
      // The local preview evaluates the original WXML templates in the browser.
      response.writeHead(200, { 'Content-Type': htmlType, 'Cache-Control': 'no-store', 'X-Frame-Options': 'SAMEORIGIN' });
      return response.end(operatorPreview);
    }
    const asset = assets.get(pathname);
    if (asset) {
      const [file, type] = asset;
      return respond(response, 200, readFileSync(new URL(file, import.meta.url)), type);
    }
    if (businessGets.has(pathname) || /^\/(assets|preview|miniprogram|media)\//.test(pathname)) {
      return businessRoute(request, response);
    }
  }
  if (request.method === 'POST' && (pathname === '/api/unlock' || pathname === '/api/bench/inspect' || businessPosts.has(pathname))) {
    const origin = request.headers.origin;
    if (origin && !allowedOrigins.has(origin)) throw new BenchError(403, 'invalid_origin');
    if (businessPosts.has(pathname)) {
      await businessRoute(request, response);
      syncPhysical();
      return;
    }
    const payload = await body(request);
    if (physical) {
      const staffToken = (request.headers.authorization ?? '').replace(/^Bearer /, '');
      business.state(staffToken, testBox, 'ops');
    }
    if (pathname === '/api/bench/inspect') {
      const latest = latestOperation();
      if (!needsInspection() || payload.id !== latest?.id) throw new BenchError(409, 'inspection_required');
      inspectedId = latest.id;
      syncPhysical();
      return respond(response, 200, { ok: true });
    }
    return respond(response, 200, bench.enqueue(payload));
  }
  throw new BenchError(404, 'not_found');
}

function listener(route) {
  const timeout = publicMode ? 15000 : 5000;
  return createServer({ requestTimeout: timeout, headersTimeout: timeout }, async (request, response) => {
    try {
      await route(request, response);
    } catch (error) {
      if (error instanceof BenchError) {
        if (error.status === 413) response.setHeader('Connection', 'close');
        respond(response, error.status, { error: error.message });
      } else if (error instanceof RuleError) {
        respond(response, error.status, { error: error.status === 401 || error.status === 403 ? 'operator_login_required' : error.message });
      } else {
        console.error(error);
        respond(response, 500, { error: 'internal_error' });
      }
    }
  });
}

const web = listener(webRoute);
const devices = lanDevice ? listener(deviceRoute) : null;
let stopSimulator = () => {};

function listen(server, address, port) {
  return new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(port, address, resolve);
  });
}

try {
  if (devices) {
    await listen(devices, deviceHost, devicePort);
    console.log(`设备接口 http://${deviceHost}:${devicePort} · ${deviceId} · 通道 ${channels.join(', ')}`);
  }

  await listen(web, '127.0.0.1', webPort);
  if (publicMode) console.log(`公网设备接口 https://${publicHost}/v1/devices/${deviceId}/poll`);
  console.log(`商品网站 ${baseUrl} · 开锁页 ${baseUrl}/ · ${mode}`);
  if (!physical) stopSimulator = startSimulator({ baseUrl, deviceId, token });
  else setInterval(() => {
    try {
      syncPhysical();
    } catch (error) {
      console.error(error);
    }
  }, 400).unref();
} catch (error) {
  console.error(error.message);
  devices?.close();
  web.close();
  process.exitCode = 1;
}

for (const event of ['SIGINT', 'SIGTERM']) {
  process.once(event, () => {
    stopSimulator();
    web.close();
    devices?.close();
  });
}
