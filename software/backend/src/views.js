import { byId, queue, online, occupied, current, isCellFree } from './core.js'
import { doors as defaultDoors } from './layout.js'

function summary(x) {
  const {
    id,
    cell,
    title,
    category,
    condition,
    description,
    icon,
    photo,
    price,
    rent,
    peer,
    revision,
  } = x
  return { id, cell, title, category, condition, description, icon, photo, price, rent, peer, revision }
}
export function catalog(s, cfg, now) {
  return {
    now,
    demo: cfg.demo,
    boxes: s.boxes.map((b) => {
      const up = online(b, cfg, now)
      const items = up
        ? s.items
            .filter(
              (x) => x.box === b.id && x.state === 'ready' && !x.rent && !b.blocked.includes(x.cell)
            )
            .map(summary)
        : []
      return { id: b.id, name: b.name, online: up, items }
    }),
  }
}
export function view(s, sql, cfg, now, user, box, includeOperations = true) {
  const doors = cfg.doors ?? defaultDoors
  const b = byId(s.boxes, box),
    uid = user.id
  const staff = !!user.staff && (!user.boxes || user.boxes.includes(box))
  const up = online(b, cfg, now),
    r = cfg.rules
  const q = queue(s, box),
    pos = q.findIndex((t) => t.uid === uid),
    turn = q[pos]
  const mine = (x) => x.box === box && x.uid === uid
  const items = s.items.filter((x) => x.box === box)
  const orders = s.orders.filter(mine).reverse()
  const move = s.moves.find((x) => mine(x) && !x.end)
  const cells = doors.map((d) => {
    const x = occupied(s, box, d.id),
      bad = b.blocked.includes(d.id)
    const state = bad ? 'blocked' : x?.state || 'free'
    return {
      ...d,
      state,
      blocked: bad,
      available: up && state === 'ready',
      item:
        x && (state === 'ready' || (staff && includeOperations) || x.owner === uid)
          ? { ...summary(x), own: x.owner === uid }
          : null,
    }
  })
  const account = byId(s.people, uid)
  const depositBoxes = { small: [], large: [] }
  const orderedBoxes = [b, ...s.boxes.filter((x) => x.id !== box)]
  for (const cabinet of orderedBoxes) {
    if (!online(cabinet, cfg, now)) continue
    for (const size of ['small', 'large']) {
      const cells = doors.filter(
        (door) => door.zone === 'T' && door.size === size && isCellFree(s, cabinet, door.id)
      )
      if (cells.length) {
        depositBoxes[size].push({ id: cabinet.id, name: cabinet.name, cells })
      }
    }
  }
  const data = {
    now,
    demo: cfg.demo,
    rules: r,
    me: { name: user.name, staff, score: account.score, limited: account.score < r.limit },
    box,
    boxes: s.boxes.map((x) => ({ id: x.id, name: x.name, online: online(x, cfg, now) })),
    depositBoxes,
    online: up,
    cells,
    ...(cfg.cabinetLayout ? { cabinetLayout: cfg.cabinetLayout } : {}),
    peopleAhead: q.length,
    queue: turn
      ? {
          id: turn.id,
          ahead: pos,
          number: turn.number,
          order: turn.order,
          until: turn.turn && !turn.order ? turn.turn + r.turnSeconds * 1000 : 0,
        }
      : null,
    move,
    orders,
    owned: items.filter((x) => x.peer && x.owner === uid && x.state !== 'removed').reverse(),
    sales: s.orders
      .filter((x) => x.box === box && x.peer && x.seller === uid && x.state === 'bought')
      .map(({ id, title, total, cell, finished, settlement }) => ({
        id,
        title,
        total,
        cell,
        finished,
        settlement,
      }))
      .reverse(),
    cases: s.cases.filter((t) => t.uid === uid).reverse(),
    scores: s.scores.filter((x) => x.uid === uid).reverse(),
    other: s.orders
      .filter((o) => o.uid === uid && o.box !== box && !o.finished)
      .map((o) => ({ box: o.box, title: o.title, due: o.due })),
    lastMove: s.moves.filter(mine).at(-1),
  }
  if (staff && includeOperations)
    data.ops = {
      paused: b.paused,
      move: current(s, box),
      items: items.filter((x) => !['draft', 'sold', 'removed'].includes(x.state)),
      orders: s.orders
        .filter((x) => x.box === box && (!x.finished || x.settlement === 'pending'))
        .map(({ payArgs, ...o }) => o),
      cases: s.cases.filter((x) => x.box === box && !x.resolved),
      lastCheck: b.lastCheck,
      logs: sql
        .prepare('SELECT * FROM audit WHERE target LIKE ? ORDER BY seq DESC LIMIT 24')
        .all(box + '/%'),
    }
  return data
}
