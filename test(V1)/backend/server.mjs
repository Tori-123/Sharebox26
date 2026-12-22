import { createServer } from 'node:http';
import { readFileSync } from 'node:fs';
import { createHash, randomBytes, timingSafeEqual } from 'node:crypto';
import { isIPv4 } from 'node:net';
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
if (channels.length !== 3 || new Set(channels).size !== 3) {
  throw new Error('DEVICE_CHANNELS must specify three distinct channels');
}
const token = physical ? env.DEVICE_TOKEN : randomBytes(32).toString('hex');
if (!deviceId || !identifier.test(deviceId)) throw new Error('Invalid DEVICE_ID');
if (!token || !/^[a-zA-Z0-9_-]{24,128}$/.test(token)) throw new Error('Invalid DEVICE_TOKEN');
const deviceHost = env.DEVICE_HOST ?? '';
const devicePort = physical ? integer(env.DEVICE_PORT ?? '3271', 'DEVICE_PORT', 1024, 65535) : null;
if (physical && (!isIPv4(deviceHost) || !/^(10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[01])\.)/.test(deviceHost))) {
  throw new Error('DEVICE_HOST must be the private IPv4 address of the test Wi-Fi interface');
}

const assets = new Map([
  ['/', ['../frontend/index.html', 'text/html; charset=utf-8']],
  ['/app.js', ['../frontend/app.js', 'text/javascript; charset=utf-8']],
  ['/style.css', ['../frontend/style.css', 'text/css; charset=utf-8']],
  ['/website/style.css', ['../../software/frontend/website/style.css', 'text/css; charset=utf-8']],
  ['/assets/brand.svg', ['../../software/frontend/miniprogram/assets/brand.svg', 'image/svg+xml']],
  ['/assets/cabinet.svg', ['../../software/frontend/miniprogram/assets/cabinet.svg', 'image/svg+xml']],
]);
const digest = value => createHash('sha256').update(value).digest();
const credential = digest(`Bearer ${token}`);
const bench = createBench({ mode, deviceId, channels, log: entry => console.log(JSON.stringify(entry)) });

function respond(response, status, data, type = 'application/json; charset=utf-8') {
  response.writeHead(status, {
    'Content-Type': type,
    'Cache-Control': 'no-store',
    'X-Content-Type-Options': 'nosniff',
    'Content-Security-Policy': "default-src 'self'; frame-ancestors 'none'; base-uri 'none'",
  });
  response.end(Buffer.isBuffer(data) ? data : JSON.stringify(data));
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
  const result = match[2] === 'poll' ? bench.poll(payload) : bench.result(payload);
  respond(response, 200, result);
}

async function webRoute(request, response) {
  if (request.headers.host !== host) throw new BenchError(403, 'invalid_host');
  if (!physical && request.url.startsWith('/v1/devices/')) return deviceRoute(request, response);
  if (request.method === 'GET') {
    if (request.url === '/api/state') return respond(response, 200, bench.snapshot());
    const asset = assets.get(request.url);
    if (asset) {
      const [file, type] = asset;
      return respond(response, 200, readFileSync(new URL(file, import.meta.url)), type);
    }
  }
  if (request.method === 'POST' && request.url === '/api/unlock') {
    if (request.headers.origin !== baseUrl) throw new BenchError(403, 'invalid_origin');
    return respond(response, 200, bench.enqueue(await body(request)));
  }
  throw new BenchError(404, 'not_found');
}

function listener(route) {
  return createServer({ requestTimeout: 5000, headersTimeout: 5000 }, async (request, response) => {
    try {
      await route(request, response);
    } catch (error) {
      if (error instanceof BenchError) {
        if (error.status === 413) response.setHeader('Connection', 'close');
        respond(response, error.status, { error: error.message });
      } else {
        console.error(error);
        respond(response, 500, { error: 'internal_error' });
      }
    }
  });
}

const web = listener(webRoute);
const devices = physical ? listener(deviceRoute) : null;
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
  console.log(`测试网页 ${baseUrl} · ${mode}`);
  if (!physical) stopSimulator = startSimulator({ baseUrl, deviceId, token });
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
