import { createHash, randomBytes } from 'node:crypto'
import { database } from './store.js'
import { byId, check, text, tick, audit, claim, feedback, current, RuleError } from './core.js'
import { mappingVersion } from './layout.js'
import { init } from './config.js'
import { perform } from './actions.js'
import { settle } from './payments.js'
import { catalog, view } from './views.js'

const hash = (value) => createHash('sha256').update(value).digest('hex')
export function createService(cfg, file = ':memory:', clock = Date.now) {
  const db = database(file)
  const { sql, transaction } = db
  sql.exec('CREATE TABLE IF NOT EXISTS installation(id INTEGER PRIMARY KEY,mode TEXT)')
  const mode = cfg.demo ? 'demo' : 'bridge'
  sql.prepare('INSERT OR IGNORE INTO installation VALUES (1,?)').run(mode)
  if (sql.prepare('SELECT mode FROM installation WHERE id=1').get().mode !== mode) {
    db.close()
    throw Error('禁止混用演示和对接数据库')
  }
  transaction((s) => init(s, cfg, clock()))
  function update(s, now) {
    tick(s, cfg, now)
    if (cfg.demo && !cfg.physical)
      for (const b of s.boxes) {
        const cmd = claim(s, b, cfg, now)
        if (cmd) feedback(s, b, now, { ...cmd, event: 'open' })
      }
  }
  function poll() {
    transaction((s) => update(s, clock()))
  }
  async function login(p) {
    let user
    if (cfg.demo) {
      user = byId(cfg.people, p.account)
      check(user && (!user.staff || cfg.demoPin === p.pin), '账号或值班码错误', 403)
    } else {
      check(text(p.code), '请通过微信登录', 401)
      const params = new URLSearchParams({
        appid: cfg.appId,
        secret: cfg.secret,
        js_code: p.code,
        grant_type: 'authorization_code',
      })
      const res = await fetch('https://api.weixin.qq.com/sns/jscode2session?' + params, {
        signal: AbortSignal.timeout(7000),
      })
      const { openid } = await res.json()
      user = cfg.people.find((x) => x.openid === openid)
      check(user && openid, '未绑定校园身份，请联系运营人员', 403)
    }
    const token = randomBytes(32).toString('hex')
    sql.prepare('DELETE FROM sessions WHERE expires<=?').run(clock())
    sql.prepare('INSERT INTO sessions VALUES(?,?,?)').run(hash(token), user.id, clock() + 86400000)
    return { token }
  }
  function auth(token) {
    const row = sql
      .prepare('SELECT uid FROM sessions WHERE token=? AND expires>?')
      .get(hash(token), clock())
    const user = byId(cfg.people, row?.uid)
    check(user, '请重新登录', 401)
    return user
  }
  function requireOperator(user, box) {
    check(user.staff && (!user.boxes || user.boxes.includes(box)), '仅限本柜运营人员', 403)
  }
  function state(token, box, mode) {
    const u = auth(token)
    check(byId(cfg.boxes, box), '柜号不存在', 404)
    if (mode === 'ops') requireOperator(u, box)
    return transaction((s) => {
      const now = clock()
      update(s, now)
      return view(s, sql, cfg, now, u, box, mode !== 'customer')
    })
  }
  function action(token, p, key, mode) {
    const u = auth(token),
      now = clock()
    if (mode === 'ops') requireOperator(u, p.box)
    check(typeof key === 'string' && /^[a-zA-Z0-9_-]{8,100}$/.test(key), '缺少请求编号', 400)
    const signature = hash(JSON.stringify(p))
    const target = [p.box, p.order || p.item || p.move || p.caseId || p.cell || ''].join('/')
    try {
      return transaction((s) => {
        const prev = sql.prepare('SELECT * FROM receipts WHERE uid=? AND key=?').get(u.id, key)
        if (prev) {
          check(prev.digest === signature, '重复的请求编号')
          return JSON.parse(prev.response)
        }
        update(s, now)
        const result = perform(s, sql, cfg, u, now, p)
        update(s, now)
        sql
          .prepare('INSERT INTO receipts VALUES(?,?,?,?)')
          .run(u.id, key, signature, JSON.stringify(result))
        audit(sql, now, u.id, text(p.action, 30), target)
        return result
      })
    } catch (err) {
      audit(
        sql,
        now,
        u.id,
        text(p.action, 30),
        target,
        err instanceof RuleError ? err.message : 'error'
      )
      throw err
    }
  }
  function bridge(token, p) {
    check(!cfg.demo && token, '未启用网关', 403)
    return transaction((s) => {
      const now = clock()
      tick(s, cfg, now)
      if (token === cfg.gateway) {
        if (p.action === 'jobs')
          return s.jobs
            .filter((j) => !j.done)
            .map((j) => {
              const o = byId(s.orders, j.order)
              return {
                ...j,
                openid: byId(cfg.people, o.uid).openid,
                title: o.title,
                prepared: !!o.payArgs,
              }
            })
        check(p.action === 'settle')
        settle(s, now, p)
        audit(sql, now, 'gateway', p.action, p.id)
        return { ok: true }
      }
      const spec = byId(cfg.boxes, p.box)
      check(spec?.key === token && p.mapping === spec.mapping, '柜体凭证或映射版本错误', 403)
      const b = byId(s.boxes, p.box)
      b.seen = now
      if (p.action === 'poll') return { command: claim(s, b, cfg, now) }
      check(p.action === 'feedback')
      feedback(s, b, now, p)
      audit(sql, now, b.id, p.event, b.id + '/' + p.id)
      return { ok: true }
    })
  }
  return {
    login,
    state,
    action,
    poll,
    bridge,
    close: db.close,
    logout(token) {
      sql.prepare('DELETE FROM sessions WHERE token=?').run(hash(token))
    },
    public: () => transaction((s) => catalog(s, cfg, clock())),
    availableDoors(box, ids) {
      return transaction((s) => {
        const cabinet = byId(s.boxes, box)
        return cabinet && !cabinet.paused ? ids.filter((cell) => !cabinet.blocked.includes(cell)) : []
      })
    },
    touch(box) {
      return transaction((s) => {
        const cabinet = byId(s.boxes, box)
        if (cabinet) cabinet.seen = clock()
      })
    },
    pendingMove(box) {
      return transaction((s) => {
        const move = current(s, box)
        return move && move.state === 'waiting' ? { id: move.id, cell: move.cell, state: move.state } : null
      })
    },
    currentMove(box) {
      return transaction((s) => {
        const move = current(s, box)
        return move ? { id: move.id, cell: move.cell, state: move.state } : null
      })
    },
    claimMove(box) {
      return transaction((s) => {
        const cabinet = byId(s.boxes, box)
        check(cabinet, '柜号不存在', 404)
        return claim(s, cabinet, cfg, clock())
      })
    },
    deviceFeedback(box, payload) {
      return transaction((s) => {
        const cabinet = byId(s.boxes, box)
        check(cabinet, '柜号不存在', 404)
        const move = current(s, box)
        check(move && move.id === payload.id && move.cell === payload.cell, '反馈与柜门授权不一致')
        feedback(s, cabinet, clock(), {
          id: move.id,
          cell: move.cell,
          mapping: move.mapping || mappingVersion,
          event: payload.event,
        })
        return { ok: true }
      })
    },
    image(key) {
      return sql.prepare('SELECT bytes FROM media WHERE id=?').get(key)?.bytes
    },
  }
}
