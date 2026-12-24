import { id } from './store.js'
import { mappingVersion } from './layout.js'

export class RuleError extends Error {
  constructor(message, status = 409) {
    super(message)
    this.status = status
  }
}
export function check(ok, message = '状态已变化，请刷新', status) {
  if (!ok) throw new RuleError(message, status)
}
export const text = (value, max = 120) => (typeof value === 'string' ? value.trim().slice(0, max) : '')
export const byId = (list, key) => list.find((x) => x.id === key)
export const live = (x) => !['sold', 'removed', 'draft'].includes(x.state)
export const occupied = (s, b, c) => s.items.find((x) => x.box === b && x.cell === c && live(x))
export const isCellFree = (s, box, cell) =>
  !box.blocked.includes(cell) && !occupied(s, box.id, cell)
export const queue = (s, b) =>
  s.tickets.filter((t) => t.box === b && !t.end).sort((a, b) => a.number - b.number)
export const current = (s, b) => s.moves.find((m) => m.box === b && !m.end)
export const online = (b, cfg, now) =>
  !b.paused &&
  (cfg.physical
    ? b.seen > 0 && now - b.seen < (cfg.onlineMs || 3500)
    : cfg.demo || (b.seen > 0 && now - b.seen < 30000))
export function audit(sql, now, actor, action, target, result = 'ok') {
  sql
    .prepare('INSERT INTO audit(at,actor,action,target,result) VALUES(?,?,?,?,?)')
    .run(now, actor, action, String(target || '').slice(0, 120), result)
}
export function inHours(now, r) {
  const hour = Number(
    new Intl.DateTimeFormat('en-GB', {
      timeZone: r.timezone,
      hourCycle: 'h23',
      hour: '2-digit',
    }).format(now)
  )
  return hour >= r.openHour && hour < r.closeHour
}
export function closeTicket(s, t, now, reason) {
  t.end = now
  t.reason = reason
  const next = queue(s, t.box)[0]
  if (next && !next.turn) next.turn = now
}
export function release(s, o, now) {
  const t = byId(s.tickets, o.ticket)
  if (t && !t.end) closeTicket(s, t, now, o.state)
}
export function cancel(s, o, now) {
  check(o.state === 'pending' || o.state === 'paying')
  o.state = 'cancelled'
  o.finished = now
  byId(s.items, o.item).state = 'ready'
  release(s, o, now)
}
export function incident(s, now, uid, kind, reason, o, item) {
  const target = o?.id || item?.id
  const existing = s.cases.find(
    (t) => t.uid === uid && t.kind === kind && t.target === target && !t.resolved
  )
  if (existing) return existing
  const t = {
    id: id(),
    box: o?.box || item.box,
    uid,
    kind,
    reason,
    created: now,
    target,
    cell: o?.cell || item.cell,
    order: o?.id,
    item: o?.item || item.id,
    title: o?.title || item.title,
  }
  s.cases.push(t)
  return t
}
export function score(s, o, at, kind, reason, r) {
  const user = byId(s.people, o.uid)
  if (s.scores.some((x) => x.order === o.id && x.kind === kind)) return
  const charge = s.scores.find((x) => x.order === o.id && x.kind === 'late')
  if (kind === 'restore') check(charge, '没有可纠正的扣分')
  const before = user.score
  user.score += kind === 'late' ? -Math.min(before, o.penalty) : charge.before - charge.after
  s.scores.push({
    id: id(),
    uid: o.uid,
    box: o.box,
    order: o.id,
    kind,
    reason,
    at,
    before,
    after: user.score,
    rule: o.rule || r.version,
  })
}
export function late(s, o, at, r) {
  if (o.state !== 'renting' || o.exempt || o.hold || at <= o.due + o.grace) return
  // A closed return is pending confirmation. Judge the recorded hand-off, not
  // the time a client reconnects or the operator finishes the inspection.
  const handoff = s.moves.find(
    (m) => m.order === o.id && m.purpose === 'return' && !m.end && m.state === 'closed'
  )
  if (handoff && handoff.closed <= o.due + o.grace) return
  score(s, o, at, 'late', o.title + ' 逾期未还', r)
}
export function tick(s, cfg, now) {
  const r = cfg.rules
  for (const o of s.orders) {
    if (o.state === 'pending' && now >= o.expires) cancel(s, o, now)
    late(s, o, now, r)
  }
  for (const b of s.boxes) {
    for (const waiting of queue(s, b.id).slice(1)) {
      if (byId(s.people, waiting.uid).score < r.limit) closeTicket(s, waiting, now, 'restricted')
    }
    let head = queue(s, b.id)[0]
    while (head) {
      const blocked = byId(s.people, head.uid).score < r.limit
      const order = byId(s.orders, head.order)
      if (order) {
        if (order.state === 'pending' && blocked) cancel(s, order, now)
        else break // payment uncertain, paid or under investigation
      } else if (blocked || now >= head.turn + r.turnSeconds * 1000) {
        closeTicket(s, head, now, blocked ? 'restricted' : 'timeout')
      } else break
      head = queue(s, b.id)[0]
    }
    for (const m of s.moves.filter((m) => m.box === b.id && !m.end)) {
      if (m.state === 'waiting' && now >= m.expires) {
        m.state = 'expired'
        m.end = now
      } else if (m.state === 'sent' && now >= m.expires) {
        m.state = 'unknown' // never silently release a potentially open door
      }
    }
  }
}

export function enqueue(s, b, user, now, purpose, item, order, doors) {
  check(
    !s.moves.some((m) => !m.end && (m.uid === user.id || m.item === item.id)),
    '请先完成上次柜门操作'
  )
  check(!b.blocked.includes(item.cell) && doors.some((d) => d.id === item.cell), '格口不可用')
  const m = {
    id: id(),
    box: b.id,
    uid: user.id,
    cell: item.cell,
    item: item.id,
    order: order?.id,
    title: item.title,
    purpose,
    created: now,
    expires: now + 60000,
    state: 'waiting',
  }
  s.moves.push(m)
  return m
}
// A controller claims one command once. A lost response is reconciled manually,
// never by replaying a pulse. One open/unknown door blocks other moves.
export function claim(s, b, cfg, now) {
  const m = current(s, b.id)
  if (!m || m.state !== 'waiting' || !online(b, cfg, now)) return null
  const item = occupied(s, b.id, m.cell)
  const o = byId(s.orders, m.order)
  const valid =
    cfg.people.some((person) => person.id === m.uid) &&
    item?.id === m.item &&
    !b.blocked.includes(m.cell) &&
    m.expires > now &&
    {
      pick: o?.uid === m.uid && o.state === 'paid' && (o.rent || queue(s, b.id)[0]?.id === o.ticket),
      return: o?.uid === m.uid && o.state === 'renting',
      store: item.state === 'loading',
      withdraw: item.state === 'withdrawing',
    }[m.purpose]
  if (!valid) {
    m.state = 'expired'
    m.end = now
    return null
  }
  m.state = 'sent'
  m.sent = now
  m.expires = now + 15000
  m.mapping = cfg.demo ? mappingVersion : byId(cfg.boxes, b.id).mapping
  return { id: m.id, cell: m.cell, box: m.box, mapping: m.mapping, expires: m.expires }
}
export function feedback(s, b, now, p) {
  const m = byId(s.moves, p.id)
  check(m && m.box === b.id && m.cell === p.cell && m.mapping === p.mapping, '反馈与柜门授权不一致')
  if (m.state === p.event || (p.event === 'open' && m.opened) || (p.event === 'closed' && m.closed))
    return
  check(!m.end && m === current(s, b.id), '该次操作已结束')
  if (p.event === 'open') {
    check(['sent', 'unknown'].includes(m.state))
    m.opened = now
  } else if (p.event === 'closed') {
    check(m.state === 'open', '未收到开门记录')
    m.closed = now
  } else if (p.event === 'failed') {
    check(['sent', 'unknown'].includes(m.state))
    m.end = now
  } else check(false, '未知设备反馈')
  m.state = p.event
}
