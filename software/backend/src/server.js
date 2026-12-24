import { createServer } from 'node:http'
import { mkdirSync, readFileSync } from 'node:fs'
import { resolve, extname, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { createService } from './service.js'
import { options } from './config.js'
import { check, RuleError } from './core.js'

const root = fileURLToPath(new URL('../../frontend/', import.meta.url))
const operatorOnly = new Set([
  'stock', 'approve', 'reject', 'inspect', 'resolve', 'settle', 'maintenance', 'pause',
  'reconcile', 'staffConfirm',
])
const operatorActions = new Set([...operatorOnly, 'edit', 'withdraw', 'resume'])
const mime = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css',
  '.wxss': 'text/plain',
  '.wxml': 'text/plain',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
}
async function body(req) {
  check(req.headers['content-type']?.startsWith('application/json'), '需要 JSON 数据', 400)
  const chunks = []
  let length = 0
  for await (const c of req) {
    length += c.length
    check(length < 800000, '图片或内容过大', 413)
    chunks.push(c)
  }
  try {
    const p = JSON.parse(Buffer.concat(chunks).toString())
    if (p && typeof p === 'object' && !Array.isArray(p)) return p
  } catch {}
  throw new RuleError('请求格式有误', 400)
}
export function server(cfg, service) {
  return createServer(requestHandler(cfg, service))
}

export function requestHandler(cfg, service) {
  return async (req, res) => {
    function send(data, type = 'application/json; charset=utf-8', code = 200) {
      res.writeHead(code, {
        'Content-Type': type,
        'Cache-Control': 'no-store',
        'X-Content-Type-Options': 'nosniff',
        'Referrer-Policy': 'no-referrer',
        'Cross-Origin-Resource-Policy': 'same-origin',
      })
      res.end(type.startsWith('application/json') ? JSON.stringify(data) : data)
    }
    try {
      const { pathname: path, searchParams } = new URL(req.url, 'http://localhost')
      const token = (req.headers.authorization || '').replace(/^Bearer /, '')
      if (cfg.demo) {
        const host = req.headers.host || ''
        const localHost = /^(localhost|127\.0\.0\.1)(:\d+)?$/.test(host)
        const lanHost =
          cfg.physical &&
          /^(10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})(:\d+)?$/.test(
            host
          )
        const publicHost =
          cfg.publicHost && (host === cfg.publicHost || host === cfg.publicHost + ':443')
        check(localHost || lanHost || publicHost, '演示仅支持本机', 403)
      }
      if (req.method === 'GET') {
        if (path === '/api/state') return send(service.state(token, searchParams.get('box'), 'customer'))
        if (path === '/api/ops/state') return send(service.state(token, searchParams.get('box'), 'ops'))
        if (path === '/api/config')
          return send({
            demo: cfg.demo,
            physical: !!cfg.physical,
            accounts: cfg.demo ? cfg.people : [],
            first: cfg.boxes[0].id,
          })
        if (/^\/media\/[a-f0-9-]+$/.test(path)) {
          const img = service.image(path.slice(7))
          check(img, '图片不存在', 404)
          return send(img, img[0] === 255 ? 'image/jpeg' : 'image/png')
        }
        if (cfg.demo && path === '/') {
          res.writeHead(302, { Location: '/preview/' })
          return res.end()
        }
        let rel = path.slice(1)
        if (rel === 'preview/' || rel === 'preview') rel = 'preview/index.html'
        if (rel.startsWith('assets/')) rel = 'miniprogram/' + rel
        const allowed =
          rel.startsWith('miniprogram/assets/') ||
          (cfg.demo && (rel.startsWith('preview/') || rel.startsWith('miniprogram/')))
        check(
          allowed && /^[a-zA-Z0-9_./-]+$/.test(rel) && !rel.includes('..') && mime[extname(rel)],
          '页面不存在',
          404
        )
        return send(readFileSync(resolve(root, rel)), mime[extname(rel)])
      }
      if (req.method === 'POST') {
        const p = await body(req)
        if (path === '/api/login') return send(await service.login(p))
        if (path === '/api/logout') {
          service.logout(token)
          return send({ ok: true })
        }
        if (path === '/api/action') {
          check(!operatorOnly.has(p.action), '请从运营接口执行此操作', 403)
          return send(service.action(token, p, req.headers['idempotency-key'], 'customer'))
        }
        if (path === '/api/ops/action') {
          check(operatorActions.has(p.action), '此操作不属于运营接口', 400)
          return send(service.action(token, p, req.headers['idempotency-key'], 'ops'))
        }
        if (path === '/bridge') return send(service.bridge(token, p))
      }
      throw new RuleError('找不到该接口', 404)
    } catch (e) {
      const status = e.status || (e.code === 'ENOENT' ? 404 : 500)
      if (status === 500) console.error(e.name, e.code, e.stack?.split('\n')[1])
      send({ error: e instanceof RuleError ? e.message : '服务暂不可用' }, undefined, status)
    }
  }
}
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const cfg = options(),
    port = Number(process.env.PORT || 3260)
  const file =
    process.env.SB_DATA ||
    fileURLToPath(new URL('../data/' + (cfg.demo ? 'demo' : 'bridge') + '.sqlite', import.meta.url))
  mkdirSync(dirname(file), { recursive: true })
  const service = createService(cfg, file)
  setInterval(() => {
    try {
      service.poll()
    } catch (e) {
      console.error('后台任务失败', e.code)
    }
  }, 3000).unref()
  server(cfg, service).listen(port, '127.0.0.1', () => {
    console.log('Sharebox26 API · http://127.0.0.1:' + port)
    if (cfg.demo) console.log('演示 · http://127.0.0.1:' + port + '/preview/ （模拟支付与柜门）')
  })
}
