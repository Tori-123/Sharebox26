import { id } from './store.js'
import { doors as defaultDoors } from './layout.js'
import {
  byId,
  check,
  text,
  live,
  isCellFree,
  online,
  queue,
  closeTicket,
  current,
  cancel,
  score,
  late,
  release,
  enqueue,
  feedback,
  incident,
  inHours,
} from './core.js'
import { request } from './payments.js'

function fields(p, peer) {
  const title = text(p.title, 30),
    description = text(p.description, 180),
    category = text(p.category, 18) || '校园用品'
  const condition = text(p.condition, 15)
  check(
    title && Number.isSafeInteger(p.price) && p.price > 0 && p.price <= 9999999,
    '请填写商品名和有效价格'
  )
  check(
    !/饮[料品]|可乐|汽水|奶茶|咖啡|果汁|矿泉水|啤酒/.test(title + category + description),
    '校园规则禁止销售饮料'
  )
  check(!peer || condition, '请填写成色')
  return { title, description, category, condition, price: p.price }
}
function photo(sql, p, existing) {
  if (!p.photo) return existing
  check(typeof p.photo === 'string' && p.photo.length <= 750000, '请压缩图片后再试')
  const buf = Buffer.from(p.photo, 'base64')
  check(['ffd8ff', '89504e'].includes(buf.subarray(0, 3).toString('hex')), '仅支持 JPG、PNG')
  const key = id()
  sql.prepare('INSERT INTO media VALUES (?,?)').run(key, buf)
  return key
}

export function perform(s, sql, cfg, user, now, p) {
  const doors = cfg.doors ?? defaultDoors
  const uid = user.id,
    r = cfg.rules
  const b = byId(s.boxes, p.box)
  check(b, '柜号不存在', 404)
  const box = b.id
  const staff = !!user.staff && (!user.boxes || user.boxes.includes(box))
  const operator = () => check(staff, '仅限本柜运营人员', 403)
  const qualified = () => check(byId(s.people, uid).score >= r.limit, '信誉受限，暂停购买与新租借')
  const available = () => check(online(b, cfg, now), '柜体离线或检修中')
  const line = queue(s, box),
    ticket = line.find((t) => t.uid === uid)
  const first = () =>
    check(ticket && ticket === line[0] && ticket.id === p.ticket, '请扫码并等待轮到本人')
  const item = byId(s.items, p.item)
  const own = () =>
    check(item && item.box === box && (item.peer ? item.owner === uid : staff), '无权管理该商品', 403)
  const o = byId(s.orders, p.order)
  const buyer = () => check(o && o.box === box && o.uid === uid, '无权访问此订单', 403)
  const door = (purpose, x, order) => {
    available()
    const move = enqueue(s, b, user, now, purpose, x, order, doors)
    return { move: move.id, cell: move.cell }
  }
  const noMove = (x) =>
    check(!s.moves.some((m) => !m.end && m.item === x), '请先核实并完成当前开门操作')
  const clearCell = (c) => check(isCellFree(s, b, c), '格口已占用或停用，请重新选择')
  const ownDraft = () => {
    check(item?.peer && item.owner === uid, '无权存入此商品', 403)
    check(item.state === 'draft', '只有草稿可以选择存入格口')
  }
  const deposit = (draft) => {
    const cell = doors.find((x) => x.id === p.cell && x.zone === 'T' && x.size === draft.size)
    check(cell, '请选择尺寸相符的 T 区格口')
    clearCell(cell.id)
    draft.box = box
    draft.cell = cell.id
    draft.state = 'loading'
    return door('store', draft)
  }
  const canBuy = (x) => {
    qualified()
    available()
    check(
      x && x.box === box && x.state === 'ready' && !b.blocked.includes(x.cell),
      '商品已售罄或暂不可用'
    )
    check(!x.peer || x.owner !== uid, '不能购买自己的商品')
    if (!x.rent) first()
  }
  switch (p.action) {
    case 'join': {
      qualified()
      available()
      if (ticket) return { ticket: ticket.id }
      const t = { id: id(), box, uid, number: ++b.seq, joined: now, turn: line.length ? null : now }
      s.tickets.push(t)
      return { ticket: t.id }
    }
    case 'leave': {
      check(ticket && ticket.id === p.ticket, '已离队')
      if (ticket.order) {
        const order = byId(s.orders, ticket.order)
        check(order.state === 'pending', '请先完成当前订单或联系值班员')
        cancel(s, order, now)
      } else closeTicket(s, ticket, now, 'left')
      break
    }
    case 'quote': {
      canBuy(item)
      const hours = item.rent ? p.hours : 0
      check(Number.isInteger(hours) && hours >= (item.rent ? 1 : 0) && hours <= r.maxHours, '租期无效')
      const due = hours ? now + hours * 3600000 : null
      for (const previous of s.quotes) {
        if (previous.uid === uid && previous.item === item.id && !previous.used)
          previous.replaced = true
      }
      const q = {
        id: id(),
        box,
        uid,
        item: item.id,
        revision: item.revision,
        ticket: item.rent ? null : ticket.id,
        price: item.price,
        total: item.price * (hours || 1),
        hours,
        due,
        rule: r.version,
        outside: !!due && !inHours(due, r),
        expires: now + r.quoteSeconds * 1000,
      }
      s.quotes.push(q)
      return q
    }
    case 'order': {
      canBuy(item)
      const q = byId(s.quotes, p.quote)
      check(
        q &&
          q.uid === uid &&
          q.item === item.id &&
          q.box === box &&
          q.revision === item.revision &&
          q.rule === r.version &&
          q.price === item.price &&
          !q.used &&
          !q.replaced &&
          q.expires > now &&
          q.hours === (item.rent ? p.hours : 0) &&
          (item.rent || q.ticket === ticket.id),
        '报价已变更，请重新确认'
      )
      check(p.total === q.total && p.confirm === true, '请确认费用和取用规则')
      check(!q.outside, '预计归还时柜体不开放，请修改时长')
      const order = {
        ...q,
        id: id(),
        quote: q.id,
        cell: item.cell,
        title: item.title,
        asset: item.asset,
        peer: item.peer,
        seller: item.owner,
        rent: item.rent,
        icon: item.icon,
        photo: item.photo,
        description: item.description,
        condition: item.condition,
        due: null,
        created: now,
        state: 'pending',
        expires: now + r.paySeconds * 1000,
        grace: r.graceMinutes * 60000,
        penalty: r.penalty,
      }
      s.orders.push(order)
      if (!item.rent) ticket.order = order.id
      else if (ticket && !ticket.order) closeTicket(s, ticket, now, 'rent')
      q.used = order.id
      item.state = 'held'
      return { order: order.id }
    }
    case 'cancel':
      buyer()
      check(o.state === 'pending', '请先核实支付结果')
      cancel(s, o, now)
      break
    case 'pay': {
      buyer()
      qualified()
      available()
      if (!o.rent) first()
      check(
        o.state === 'pending' && !b.blocked.includes(o.cell) && p.total === o.total,
        '金额或订单状态异常'
      )
      check(!o.rent || inHours(now + o.hours * 3600000, r), '应还时间超过开放时段，请取消并重新选时')
      request(s, cfg, now, o, 'charge')
      break
    }
    case 'pick':
      buyer()
      check(o.state === 'paid', '订单未付款或已处理')
      if (!o.rent) first()
      check(!o.rent || inHours(now + o.hours * 3600000, r), '到期时柜体不开放，请联系值班员')
      return door('pick', byId(s.items, o.item), o)
    case 'return':
      buyer()
      check(o.state === 'renting' && o.rent, '只有在租物品可归还')
      if (ticket && !ticket.order) closeTicket(s, ticket, now, 'return')
      return door('return', byId(s.items, o.item), o)
    case 'draft':
    case 'draftAndDeposit': {
      if (p.item !== undefined && p.item !== '') {
        ownDraft()
        if (p.action === 'draft') own()
      }
      const draft = item || {
        id: id(),
        box,
        peer: true,
        owner: uid,
        state: 'draft',
        created: now,
        rent: false,
        revision: 0,
        icon: 'box',
      }
      Object.assign(draft, fields(p, true), {
        size: p.size === 'large' ? 'large' : 'small',
        photo: photo(sql, p, draft.photo),
        revision: draft.revision + 1,
      })
      if (!item) s.items.push(draft)
      if (p.action === 'draftAndDeposit') return { item: draft.id, ...deposit(draft) }
      return { item: draft.id }
    }
    case 'stock': {
      operator()
      const d = doors.find((d) => d.id === p.cell)
      check(d && d.zone !== 'T', '请选 A、B、C 区空格')
      clearCell(d.id)
      const rent = !!p.rent,
        asset = rent ? text(p.asset, 40) : ''
      check(
        !rent || (asset && !s.items.some((x) => x.asset === asset && live(x))),
        '请填写不重复的资产编号'
      )
      const shape = fields(p, false)
      if (d.zone === 'B') check(/伞/.test(shape.title), 'B 区只放折叠伞')
      if (d.zone === 'C') check(/本|册|纸/.test(shape.title), 'C 区只放纸质笔记本')
      const x = {
        ...shape,
        id: id(),
        owner: uid,
        box,
        cell: d.id,
        rent,
        asset,
        peer: false,
        photo: photo(sql, p),
        icon: d.zone === 'B' ? 'umbrella' : d.zone === 'C' ? 'book' : 'box',
        state: 'loading',
        revision: 1,
        created: now,
      }
      s.items.push(x)
      return door('store', x)
    }
    case 'deposit': {
      ownDraft()
      return deposit(item)
    }
    case 'resume':
      own()
      check(['loading', 'withdrawing'].includes(item.state))
      return door(item.state === 'loading' ? 'store' : 'withdraw', item)
    case 'edit':
      own()
      noMove(item.id)
      check(
        ['ready', 'review'].includes(item.state) && p.revision === item.revision,
        '商品已锁定或已变化'
      )
      Object.assign(item, fields(p, item.peer), { photo: photo(sql, p, item.photo) })
      if (item.cell.startsWith('B')) check(/伞/.test(item.title), 'B 区只放折叠伞')
      if (item.cell.startsWith('C')) check(/本|册|纸/.test(item.title), 'C 区只放纸质笔记本')
      item.revision++
      if (item.peer) item.state = 'review'
      break
    case 'withdraw':
      own()
      check(['ready', 'review', 'rejected'].includes(item.state), '有买家预留或交易中，不能撤回')
      item.state = 'withdrawing'
      return door('withdraw', item)
    case 'remove':
      own()
      check(item.state === 'draft')
      item.state = 'removed'
      break
    case 'approve':
    case 'reject':
      operator()
      check(item?.box === box && item.state === 'review' && item.revision === p.revision)
      item.state = p.action === 'approve' ? 'ready' : 'rejected'
      item.reviewedBy = uid
      item.reviewed = now
      break
    case 'demoClose':
    case 'demoFail': {
      check(cfg.demo, '模拟操作不可用', 403)
      const m = current(s, box)
      check(m && m.uid === uid && m.id === p.move && m.state === 'open')
      feedback(s, b, now, { ...m, event: 'closed' })
      if (p.action === 'demoFail') {
        m.state = 'failed'
        m.end = now
      }
      break
    }
    case 'staffConfirm':
    case 'confirm': {
      const m = current(s, box)
      check(m && m.id === p.move && m.state === 'closed', '请先确认对应柜门已关闭')
      if (p.action === 'staffConfirm') {
        operator()
        check(text(p.reason), '请填写现场交接证据')
        m.review = text(p.reason)
        m.reviewer = uid
      } else check(m.uid === uid, '无权确认此操作', 403)
      const x = byId(s.items, m.item),
        order = byId(s.orders, m.order)
      check(x.cell === m.cell && live(x))
      if (m.purpose === 'store') {
        check(x.state === 'loading')
        x.state = x.peer ? 'review' : 'ready'
        x.stored = now
      } else if (m.purpose === 'withdraw') {
        check(x.state === 'withdrawing')
        x.state = 'removed'
        x.removed = now
      } else if (m.purpose === 'pick') {
        check(order.state === 'paid' && order.uid === m.uid)
        order.taken = m.closed
        if (order.rent) {
          x.state = 'rented'
          order.state = 'renting'
          order.due = order.taken + order.hours * 3600000
        } else {
          x.state = 'sold'
          order.state = 'bought'
          order.finished = now
          if (x.peer) order.settlement = 'pending'
          release(s, order, now)
        }
      } else {
        check(order.state === 'renting' && order.uid === m.uid)
        late(s, order, m.closed, r)
        order.state = 'checking'
        order.handed = m.closed
        order.receipt = m.id
        x.state = 'checking'
      }
      m.state = 'confirmed'
      m.end = now
      break
    }
    case 'help': {
      buyer()
      const reason = text(p.reason, 240)
      check(reason, '请填写情况说明')
      if (p.kind === 'pickup') {
        check(o.state === 'paid')
        const m = s.moves.find((x) => x.order === o.id && !x.end)
        if (m) {
          check(['closed', 'waiting', 'unknown'].includes(m.state), '请先关门，门状态异常时联系值班员')
          if (m.state !== 'unknown') {
            m.end = now
            m.state = 'disputed'
          }
        }
        o.state = 'help'
      } else if (p.kind === 'fault') {
        check(o.state === 'renting')
        o.hold = true
      } else if (p.kind === 'appeal') {
        check(
          s.scores.some((x) => x.order === o.id && x.kind === 'late') &&
            !s.scores.some((x) => x.order === o.id && x.kind === 'restore')
        )
      } else check(p.kind === 'feedback')
      incident(s, now, uid, p.kind, reason, o)
      break
    }
    case 'report':
      check(item && item.box === box && item.state === 'ready' && text(p.reason))
      incident(s, now, uid, 'report', text(p.reason, 240), null, item)
      break
    case 'inspect': {
      operator()
      check(o?.box === box && o.state === 'checking' && !o.hold, '先复核归还故障')
      const x = byId(s.items, o.item)
      check(['pass', 'wrong', 'damaged'].includes(p.result) && text(p.reason), '请记录实物核对结果')
      o.checked = now
      o.inspector = uid
      o.note = text(p.reason)
      if (p.result === 'wrong') {
        o.state = 'renting'
        x.state = 'rented'
        o.rejectedAt = o.handed
        o.handed = null
        o.receipt = null
        incident(s, now, o.uid, 'mismatch', o.note, o)
      } else {
        o.state = 'returned'
        o.finished = now
        x.state = p.result === 'pass' ? 'ready' : 'rejected'
        if (p.result === 'damaged') incident(s, now, o.uid, 'damage', o.note, o)
      }
      break
    }
    case 'resolve': {
      operator()
      const t = byId(s.cases, p.caseId)
      check(t && t.box === box && !t.resolved && text(p.reason), '请填写复核结果')
      const target = byId(s.orders, t.order)
      if (t.kind === 'pickup') {
        check(target.state === 'help')
        noMove(t.item)
        if (p.result === 'refund') {
          if (!b.blocked.includes(t.cell)) b.blocked.push(t.cell)
          request(s, cfg, now, target, 'refund')
        } else {
          check(p.result === 'retry')
          target.state = 'paid'
        }
      } else if (t.kind === 'fault' || t.kind === 'appeal') {
        check(['approve', 'deny'].includes(p.result))
        if (t.kind === 'fault') target.hold = false
        if (p.result === 'approve') {
          if (t.kind === 'fault') target.exempt = true
          if (s.scores.some((x) => x.order === t.order && x.kind === 'late'))
            score(s, target, now, 'restore', text(p.reason), r)
        }
      } else check(p.result === 'close')
      Object.assign(t, { resolved: now, reviewer: uid, result: p.result, reply: text(p.reason) })
      break
    }
    case 'settle':
      operator()
      check(
        o?.box === box && o.state === 'bought' && o.settlement === 'pending' && text(p.reason),
        '请提供结算凭据'
      )
      check(!s.cases.some((t) => !t.resolved && t.item === o.item), '请先处理商品争议')
      o.settlement = 'done'
      o.settledAt = now
      o.voucher = text(p.reason)
      break
    case 'reconcile': {
      operator()
      const m = current(s, box)
      check(
        m && m.id === p.move && text(p.reason) && ['unknown', 'open', 'closed'].includes(m.state),
        '请核实门与实物状态'
      )
      check(p.result === 'notDelivered' || p.result === 'closed')
      if (p.result === 'closed') {
        check(m.purpose !== 'pick' || byId(s.orders, m.order).state === 'paid', '请先核实未交付情况')
        m.state = 'closed'
        m.closed = m.closed || now
      } else {
        m.state = 'failed'
        m.end = now
      }
      m.reviewer = uid
      m.review = text(p.reason)
      break
    }
    case 'maintenance': {
      operator()
      check(text(p.reason) && doors.some((d) => d.id === p.cell), '请选择门号并填写原因')
      const blocked = b.blocked.includes(p.cell)
      check(typeof p.block === 'boolean' && p.block !== blocked)
      if (p.block) b.blocked.push(p.cell)
      else b.blocked = b.blocked.filter((c) => c !== p.cell)
      b.lastCheck = { at: now, cell: p.cell, reason: text(p.reason), uid }
      break
    }
    case 'pause':
      operator()
      check(text(p.reason) && typeof p.pause === 'boolean')
      b.paused = p.pause
      b.note = text(p.reason)
      break
    default:
      check(false, '不支持该操作', 404)
  }
  return {}
}
