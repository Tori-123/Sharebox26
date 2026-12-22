const { origin } = require('../../client')
const labels = {
  free: '空闲',
  ready: '可用',
  held: '已预留',
  rented: '在租',
  checking: '待验收',
  blocked: '停用',
  review: '待审核',
  rejected: '待取回',
  withdrawing: '撤回中',
  loading: '待存入',
  draft: '草稿',
  sold: '已售',
  pending: '待付款',
  paying: '支付核对中',
  paid: '待取物',
  bought: '已购买',
  cancelled: '已取消',
  refunding: '退款中',
  refunded: '已退款',
  renting: '租借中',
  returned: '已归还',
  help: '未取到货 · 待复核',
  store: '放入物品',
  pick: '取走物品',
  withdraw: '撤回物品',
  return: '归还物品',
  waiting: '等待开门',
  sent: '已发指令，等待门反馈',
  open: '门已打开',
  closed: '柜门已关',
  unknown: '门状态待核实',
  report: '商品举报',
  appeal: '信誉申诉',
  fault: '归还故障',
  pickup: '未取到货',
  feedback: '订单反馈',
  mismatch: '归还不符',
  damage: '物品损坏',
}
const money = (n) => (n / 100).toFixed(2)
const pad = (n) => ('0' + n).slice(-2)
let campusZone = 'Asia/Shanghai'
const date = (t) => {
  if (!t) return ''
  if (typeof Intl !== 'undefined' && Intl.DateTimeFormat) {
    try {
      return new Intl.DateTimeFormat('zh-CN', {
        timeZone: campusZone,
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        hourCycle: 'h23',
      }).format(t)
    } catch {}
  }
  const d = new Date(t)
  return (
    pad(d.getMonth() + 1) + '/' + pad(d.getDate()) + ' ' + pad(d.getHours()) + ':' + pad(d.getMinutes())
  )
}
const price = (x) => '¥' + money(x.price) + (x.rent ? ' / 时' : '')
function product(x) {
  return {
    ...x,
    cost: price(x),
    src: x.photo ? origin + '/media/' + x.photo : '/assets/' + (x.icon || 'box') + '.svg',
    tag: x.peer ? '同学交易' : x.rent ? '租借' : '购买',
    label: labels[x.state],
  }
}
function order(x, now) {
  const left = Math.ceil((x.due - now) / 60000)
  return {
    ...product(x),
    sn: x.id.slice(0, 8),
    time: date(x.created),
    amount: money(x.total),
    deadline: date(x.due),
    handTime: date(x.handed),
    takenTime: date(x.taken),
    remains:
      left > 0
        ? '还剩 ' + Math.floor(left / 60) + ' 小时 ' + (left % 60) + ' 分钟'
        : '已到期，请尽快归还',
    limit: date(x.expires),
  }
}
const incident = (t) => ({ ...t, label: labels[t.kind], time: date(t.created) })
const move = (m) => (m ? { ...m, label: labels[m.purpose], status: labels[m.state] } : null)
function display(v, filter, query, selected) {
  campusZone = v.rules.timezone
  const cells = v.cells.map((c) => ({
    ...c,
    label: labels[c.state],
    item: c.item ? product(c.item) : null,
  }))
  const layoutCells = v.cabinetLayout
    ? v.cabinetLayout.map((door) => cells.find((cell) => cell.id === door.id) ||
      { ...door, unconnected: true, label: '未接入' })
    : cells
  const list = cells.filter((c) => c.available).map((c) => c.item)
  const items = list.filter(
    (x) =>
      [true, !x.rent && !x.peer, x.rent, x.peer][filter] &&
      (x.title + x.cell + x.category).toLowerCase().includes(query.trim().toLowerCase())
  )
  const boxInfo = v.boxes.find((x) => x.id === v.box)
  const q = v.queue
  const orders = v.orders.map((o) => order(o, v.now))
  const active = orders.find((o) =>
    ['pending', 'paid', 'paying', 'help', 'refunding'].includes(o.state)
  )
  const due = orders.find(
    (o) => o.state === 'renting' && o.due - v.now <= v.rules.noticeMinutes * 60000
  )
  const ops = v.ops
  const me = v.me
  return {
    cells,
    items,
    total: list.length,
    rows: [...new Set(layoutCells.map((c) => c.row))].map((row) => ({
      row,
      cells: layoutCells.filter((c) => c.row === row),
    })),
    available: cells.filter((c) => c.state === 'free'),
    boxInfo,
    me,
    active: active || null,
    due: due || null,
    queue: q ? { ...q, seconds: q.until ? Math.max(0, Math.ceil((q.until - v.now) / 1000)) : 0 } : null,
    selected: list.find((x) => x.id === selected) || null,
    orders,
    rentCount: orders.filter((x) => x.rent).length,
    owned: v.owned.map(product),
    sales: v.sales.map((x) => ({ ...x, amount: money(x.total) })),
    cases: v.cases.map(incident),
    scores: v.scores.map((x) => ({ ...x, time: date(x.at) })),
    lastFailure:
      v.lastMove && ['failed', 'expired'].includes(v.lastMove.state) && v.now - v.lastMove.end < 60000
        ? v.lastMove.cell + ' 本次未完成，请核实后重试或在订单中反馈。'
        : '',
    move: move(v.move),
    ops: ops
      ? {
          ...ops,
          move: move(ops.move),
          cases: ops.cases.map(incident),
          items: ops.items.map(product),
          reviewCount: ops.items.filter((x) => x.state === 'review').length,
          logs: ops.logs.map((x) => ({ ...x, time: date(x.at) })),
          checks: ops.orders.filter((o) => o.state === 'checking').map((x) => order(x, v.now)),
          sales: ops.orders.filter((o) => o.settlement === 'pending').map((x) => order(x, v.now)),
        }
      : null,
  }
}
module.exports = { display, money, date }
