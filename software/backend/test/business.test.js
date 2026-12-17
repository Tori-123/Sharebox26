import test from 'node:test'
import assert from 'node:assert/strict'
import { randomUUID } from 'node:crypto'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { options } from '../src/config.js'
import { createService } from '../src/service.js'
import { parseCode } from '../../frontend/miniprogram/client.js'

const box = 'SB26-001',
  other = 'SB26-002'
async function fixture(t, rules = {}, file) {
  let now = Date.UTC(2026, 11, 16, 1)
  const cfg = options({ SB_RULES: JSON.stringify(rules) })
  let svc = createService(cfg, file, () => now)
  const accounts = {}
  for (const u of cfg.people) {
    const { token } = await svc.login({ account: u.id, pin: cfg.demoPin })
    const state = (b = box) => svc.state(token, b)
    const act = (action, params = {}, key = randomUUID()) =>
      svc.action(token, { action, box, ...params }, key)
    const item = (cell) => state().cells.find((x) => x.id === cell).item?.id
    const order = (cell, hours = 0, pay = true) => {
      const p = { item: item(cell), ticket: state().queue?.id, hours }
      const q = act('quote', p)
      const { order } = act('order', { ...p, quote: q.id, confirm: true, total: q.total })
      if (pay) act('pay', { order, total: q.total, ticket: p.ticket })
      return order
    }
    const finish = (move) => {
      act('demoClose', { move })
      act('confirm', { move })
    }
    const take = (order) => finish(act('pick', { order, ticket: state().queue?.id }).move)
    const rent = (cell = 'B01') => {
      const id = order(cell, 1)
      take(id)
      return id
    }
    const give = (order) => finish(act('return', { order }).move)
    accounts[u.id] = { state, act, order, item, take, finish, rent, give }
  }
  t.after(() => svc.close())
  return {
    ...accounts,
    svc,
    advance(ms) {
      now += ms
      svc.poll()
    },
    restart() {
      svc.close()
      svc = createService(cfg, file, () => now)
    },
  }
}
test('QR, scene, manual input and malformed codes', () => {
  for (const code of [
    'sb26-001',
    'bc=SB26-001',
    'pages/main/main?scene=bc%3DSB26-001',
    'https://campus.test/b/SB26-001',
  ])
    assert.equal(parseCode(code), box)
  for (const code of ['%', '$', 'a', 'x'.repeat(34)]) assert.equal(parseCode(code), '')
})
test('physical IDs, privacy and separate staff privileges', async (t) => {
  const { lin, svc } = await fixture(t)
  assert.equal(
    lin
      .state()
      .cells.map((c) => c.id)
      .join(' '),
    'A09 A10 A11 A12 A05 A06 A07 A08 A01 A02 A03 A04 T03 T04 T05 T06 T01 T02 B03 B04 C03 C04 B01 B02 C01 C02'
  )
  assert.equal(lin.state().ops, undefined)
  assert.throws(() => lin.act('stock', { cell: 'A08', price: 1, title: 'x' }))
  assert.throws(() => lin.act('pause', { pause: true, reason: 'x' }))
  assert.throws(() => lin.act('join', { box: 'wrong' }))
  await assert.rejects(svc.login({ account: 'staff' }))
  assert.throws(() => svc.state('lin', box))
  const web = svc.public()
  assert(web.boxes[0].items.every((x) => !x.rent && !x.owner && !x.asset))
  assert(!/uid|openid|score|command|payRef/.test(JSON.stringify(web)))
})
test('FIFO, cannot cut in, queued through payment, close and confirmation; no returns', async (t) => {
  const { lin, chen, xu, svc } = await fixture(t)
  const first = lin.act('join')
  assert.deepEqual(lin.act('join'), first)
  const { ticket } = chen.act('join')
  assert.equal(chen.state().queue.ahead, 1)
  assert.throws(() => chen.act('quote', { ticket, item: chen.item('A10') }))
  assert.throws(() => chen.act('quote', { ticket: first.ticket, item: chen.item('A10') }))
  xu.act('join', { box: other })
  assert.equal(xu.state(other).queue.ahead, 0)
  const order = lin.order('A05')
  assert.throws(() => chen.act('pick', { order }))
  assert.throws(() => lin.act('leave', first))
  assert(!svc.public().boxes[0].items.some((i) => i.cell === 'A05'))
  const key = randomUUID(),
    p = { order, ...first }
  const { move } = lin.act('pick', p, key)
  assert.equal(lin.act('pick', p, key).move, move)
  assert.throws(() => lin.act('pick', p))
  lin.act('demoClose', { move })
  assert.equal(chen.state().queue.ahead, 1)
  lin.act('confirm', { move })
  assert.equal(chen.state().queue.ahead, 0)
  assert.equal(chen.item('A05'), undefined)
  for (const action of ['refund', 'return', 'pick', 'cancel'])
    assert.throws(() => lin.act(action, { order, ...first }))
  assert.throws(() => lin.act('help', { order, kind: 'pickup', reason: 'x' }))
  assert.throws(() => lin.act('confirm', { move }))
})
test('queue expiration, cancellation and stale tickets', async (t) => {
  const { lin, chen, advance } = await fixture(t, { turnSeconds: 10, paySeconds: 5 })
  const old = lin.act('join')
  chen.act('join')
  advance(11000)
  assert.equal(chen.state().queue.ahead, 0)
  lin.act('join')
  chen.order('A04', 0, false)
  advance(6000)
  assert.equal(lin.state().queue.ahead, 0)
  assert.throws(() => lin.act('quote', { ...old, item: lin.item('A04') }))
  lin.act('leave', { ticket: lin.state().queue.id })
  assert.equal(lin.state().queue, null)
})
test('price changes invalidate quote and reservations block withdrawal', async (t) => {
  const { staff, lin } = await fixture(t)
  const p = { ...lin.act('join'), item: lin.item('A05') }
  const q = lin.act('quote', p)
  staff.act('edit', { item: p.item, title: '水笔', revision: 1, price: 900 })
  assert.throws(() => lin.act('order', { ...p, quote: q.id, total: q.total, confirm: true }))
  const order = lin.order('A05', 0, false)
  assert.throws(() => staff.act('withdraw', { item: p.item }))
  assert.throws(() => lin.act('pay', { ...p, order, total: 1 }))
  lin.act('cancel', { order })
  staff.finish(staff.act('withdraw', { item: p.item }).move)
  assert.equal(lin.item('A05'), undefined)
})
test('rent, requote, on-time return and delayed inspection', async (t) => {
  const { lin, staff, advance } = await fixture(t)
  const item = lin.item('B01')
  const q = lin.act('quote', { item, hours: 2 })
  assert.equal(q.total, 200)
  assert.throws(() => lin.act('order', { item, hours: 3, total: q.total, confirm: true, quote: q.id }))
  const order = lin.order('B01', 1)
  advance(300000)
  assert.equal(lin.state().orders[0].due, null)
  lin.take(order)
  assert.throws(() => staff.act('stock', { cell: 'B01', title: '雨伞', price: 1 }))
  advance(3600000)
  lin.give(order)
  assert.equal(lin.state().orders[0].state, 'checking')
  advance(7200000)
  assert.equal(lin.state().me.score, 100)
  assert.equal(lin.item('B01'), undefined)
  assert.throws(() => lin.act('inspect', { order, result: 'pass', reason: 'x' }))
  staff.act('inspect', { order, result: 'pass', reason: '已晾干' })
  assert.equal(lin.item('B01'), item)
})
test('return door closed on time but confirmation later does not incur a penalty', async (t) => {
  const { lin, advance } = await fixture(t)
  const order = lin.rent()
  advance(3599000)
  const { move } = lin.act('return', { order })
  lin.act('demoClose', { move })
  advance(30000)
  lin.act('confirm', { move })
  assert.equal(lin.state().me.score, 100)
})
test('overdue once, restricted users can still return and appeal', async (t) => {
  const { lin, staff, advance } = await fixture(t, { limit: 90 })
  const order = lin.rent()
  advance(3600001)
  advance(60000)
  assert.equal(lin.state().me.score, 85)
  assert.equal(lin.state().scores.length, 1)
  assert.throws(() => lin.act('join'))
  assert.throws(() => lin.order('B03', 1))
  lin.give(order)
  lin.act('help', { order, kind: 'appeal', reason: '故障期间归还' })
  const caseId = staff.state().ops.cases[0].id
  staff.act('resolve', { caseId, result: 'approve', reason: '已核实' })
  assert.equal(lin.state().me.score, 100)
  assert.throws(() => staff.act('resolve', { caseId, result: 'approve', reason: '重复' }))
  lin.act('join')
})
test('fault holds penalty, wrong item needs review and a second return', async (t) => {
  const { staff, lin, advance } = await fixture(t)
  const order = lin.rent()
  lin.act('help', { order, kind: 'fault', reason: '柜门卡住' })
  advance(3700000)
  assert.equal(lin.state().me.score, 100)
  staff.act('resolve', { caseId: staff.state().ops.cases[0].id, result: 'approve', reason: '已修复' })
  lin.give(order)
  staff.act('inspect', { order, result: 'wrong', reason: '编号不一致' })
  assert.equal(lin.state().orders[0].state, 'renting')
  lin.give(order)
  staff.act('inspect', { order, result: 'damaged', reason: '破损' })
  assert.equal(lin.item('B01'), undefined)
})
test('peer drafts, size, moderation, withdrawal, sale and settlement', async (t) => {
  const { lin, chen, staff, svc } = await fixture(t)
  const p = { title: '物理笔记', category: '书本', price: 800, condition: '九成新', size: 'large' }
  assert.throws(() => lin.act('draft', { ...p, title: '饮料' }))
  const { item } = lin.act('draft', p)
  for (const cell of ['A08', 'T05', 'T01']) assert.throws(() => lin.act('deposit', { item, cell }))
  assert.throws(() => chen.act('deposit', { item, cell: 'T02' }))
  lin.finish(lin.act('deposit', { item, cell: 'T02' }).move)
  assert(!svc.public().boxes[0].items.some((x) => x.id === item))
  staff.act('approve', { item, revision: 1 })
  assert(svc.public().boxes[0].items.some((x) => x.id === item))
  chen.act('join')
  const order = chen.order('T02')
  assert.throws(() => lin.act('withdraw', { item }))
  chen.take(order)
  assert.equal(lin.state().sales[0].settlement, 'pending')
  staff.act('settle', { order, reason: '结算记录 001' })
  assert.equal(lin.state().sales[0].settlement, 'done')
})
test('operator stocking and serial command handoff', async (t) => {
  const { staff, lin } = await fixture(t)
  const p = { title: '橡皮', price: 200 }
  assert.throws(() => staff.act('stock', { ...p, cell: 'T05' }))
  const { move } = staff.act('stock', { ...p, cell: 'A08' })
  assert.equal(lin.item('A08'), undefined)
  lin.act('join')
  const order = lin.order('A11')
  const m = lin.act('pick', { order, ticket: lin.state().queue.id })
  assert.equal(lin.state().move.state, 'waiting')
  assert.throws(() => lin.act('demoClose', m))
  staff.finish(move)
  assert.equal(lin.state().move.state, 'open')
  lin.finish(m.move)
  assert(lin.item('A08'))
})
test('failure blocks queue until review; refund invalidates authorization and isolates slot', async (t) => {
  const { lin, chen, staff, advance } = await fixture(t)
  const first = lin.act('join')
  chen.act('join')
  const order = lin.order('A04')
  const { move } = lin.act('pick', { ...first, order })
  lin.act('demoFail', { move })
  lin.act('help', { order, kind: 'pickup', reason: '未开门' })
  advance(600000)
  assert.equal(chen.state().queue.ahead, 1)
  const caseId = staff.state().ops.cases[0].id
  staff.act('resolve', { caseId, result: 'refund', reason: '确认未交付' })
  assert.equal(lin.state().orders[0].state, 'refunded')
  assert.equal(chen.state().queue.ahead, 0)
  assert.equal(chen.item('A04'), undefined)
  assert.throws(() => lin.act('pick', { ...first, order }))
  staff.act('maintenance', { cell: 'A04', block: false, reason: '检查后恢复' })
  assert(chen.item('A04'))
})
test('restart preserves sessions, ticket order, active moves and receipts', async (t) => {
  const dir = mkdtempSync(join(tmpdir(), 'sb26-test-'))
  t.after(() => rmSync(dir, { force: true, recursive: true }))
  const { lin, chen, restart } = await fixture(t, {}, join(dir, 'test.sqlite'))
  const ticket = lin.act('join')
  chen.act('join')
  const order = lin.order('C01'),
    k = randomUUID()
  const p = { order, ...ticket }
  const m = lin.act('pick', p, k)
  restart()
  assert.equal(lin.state().move.id, m.move)
  assert.deepEqual(lin.act('pick', p, k), m)
  assert.equal(chen.state().queue.ahead, 1)
  lin.finish(m.move)
})
test('closed door needs user confirmation or documented staff handoff', async (t) => {
  const { lin, chen, staff } = await fixture(t)
  const ticket = lin.act('join')
  chen.act('join')
  const order = lin.order('A10')
  const handoff = lin.act('pick', { order, ...ticket })
  const evidence = { ...handoff, reason: '现场核实买家已取走' }
  assert.throws(() => staff.act('staffConfirm', evidence))
  lin.act('demoClose', handoff)
  assert.throws(() => chen.act('staffConfirm', evidence))
  assert.throws(() => staff.act('staffConfirm', handoff))
  staff.act('staffConfirm', evidence)
  assert.equal(lin.state().orders[0].state, 'bought')
  assert.equal(chen.state().queue.ahead, 0)
  assert.throws(() => lin.act('confirm', handoff))
})
test('demo and bridge cannot share a database', async (t) => {
  const dir = mkdtempSync(join(tmpdir(), 'sb26-mode-'))
  t.after(() => rmSync(dir, { force: true, recursive: true }))
  const file = join(dir, 'test.sqlite')
  const cfg = options({})
  createService(cfg, file).close()
  assert.throws(() => createService({ ...cfg, demo: false }, file), /禁止混用/)
})
test('changing the rental duration invalidates the previous quote on the server', async (t) => {
  const { lin } = await fixture(t)
  const item = lin.item('B01')
  const q = lin.act('quote', { item, hours: 1 })
  lin.act('quote', { item, hours: 2 })
  assert.throws(
    () => lin.act('order', { item, hours: 1, total: q.total, confirm: true, quote: q.id }),
    /报价已变更/
  )
})
test('choosing a rental after scanning gives the purchase turn to the next buyer', async (t) => {
  const {lin, chen}=await fixture(t)
  lin.act('join')
  chen.act('join')
  assert.equal(chen.state().queue.ahead,1)
  const order=lin.order('B01',1,false)
  assert.equal(lin.state().queue,null)
  assert.equal(chen.state().queue.ahead,0)
  assert.equal(lin.state().orders.find(x=>x.id===order).state,'pending')
})
test('full peer zone has no fallback to unsold A/B/C doors', async (t) => {
  const { lin } = await fixture(t)
  const product = { title: '笔盒', price: 500, condition: '九成新' }
  for (const cell of ['T02', 'T05', 'T06']) {
    const { item } = lin.act('draft', { ...product, size: cell === 'T02' ? 'large' : 'small' })
    lin.finish(lin.act('deposit', { cell, item }).move)
  }
  const { item } = lin.act('draft', product)
  for (const cell of ['T06', 'A08', 'B04', 'C04'])
    assert.throws(() => lin.act('deposit', { cell, item }))
})
test('deposit options exclude occupied and disabled doors until handoff completes', async (t) => {
  const { lin, chen, staff } = await fixture(t)
  const choices = (size, cabinet = box) =>
    lin.state().depositBoxes[size].find((x) => x.id === cabinet)?.cells.map((cell) => cell.id)

  assert.deepEqual(choices('small'), ['T05', 'T06'])
  assert.deepEqual(choices('large'), ['T02'])
  assert(choices('small', other).includes('T03'))
  staff.act('maintenance', { cell: 'T05', block: true, reason: '检修' })
  assert.deepEqual(choices('small'), ['T06'])
  staff.act('pause', { box: other, pause: true, reason: '检修' })
  assert.equal(choices('small', other), undefined)

  chen.act('join')
  const order = chen.order('T03')
  assert(!choices('small').includes('T03'))
  const { move } = chen.act('pick', { order, ticket: chen.state().queue.id })
  chen.act('demoClose', { move })
  assert(!choices('small').includes('T03'))
  chen.act('confirm', { move })
  assert.deepEqual(choices('small'), ['T03', 'T06'])
})

test('an owned draft can select another cabinet, with current availability checked at deposit', async (t) => {
  const { lin, chen, staff } = await fixture(t)
  const draft = { title: '文件夹', price: 200, condition: '全新' }
  const { item } = lin.act('draft', draft)
  assert.throws(() => chen.act('deposit', { box: other, item, cell: 'T03' }), /无权/)
  staff.act('maintenance', { box: other, cell: 'T03', block: true, reason: '检修' })
  assert.throws(() => lin.act('deposit', { box: other, item, cell: 'T03' }), /不可用|占用/)
  assert.equal(lin.state().owned.find((x) => x.id === item).state, 'draft')
  const { move } = lin.act('deposit', { box: other, item, cell: 'T04' })
  assert.equal(lin.state(other).move.cell, 'T04')
  assert.equal(lin.state().owned.some((x) => x.id === item), false)
  const competitor = chen.act('draft', draft).item
  assert.throws(() => chen.act('deposit', { box: other, item: competitor, cell: 'T04' }), /占用/)
  lin.act('demoClose', { box: other, move })
  lin.act('confirm', { box: other, move })
  assert.equal(lin.state(other).owned.find((x) => x.id === item).state, 'review')
})

test('registering and reserving a sale cell are atomic and retryable', async (t) => {
  const { lin, chen, svc } = await fixture(t)
  const listing = { box: other, cell: 'T03', title: '文件夹', price: 200, condition: '全新' }
  const key = randomUUID()
  const started = lin.act('draftAndDeposit', listing, key)
  assert.deepEqual(lin.act('draftAndDeposit', listing, key), started)
  assert.equal(lin.state(other).owned.filter((x) => x.id === started.item).length, 1)
  assert.equal(lin.state(other).move.cell, 'T03')
  assert(!svc.public().boxes.find((x) => x.id === other).items.some((x) => x.id === started.item))
  assert.throws(() => chen.act('draftAndDeposit', listing), /占用/)
  assert.equal(chen.state(other).owned.length, 0)
  const { item: draft } = chen.act('draft', { ...listing, box, title: '原草稿' })
  assert.throws(() => chen.act('draftAndDeposit', { ...listing, item: draft }), /占用/)
  assert.equal(chen.state().owned.find((x) => x.id === draft).title, '原草稿')
})
