import test from 'node:test'
import assert from 'node:assert/strict'
import { randomUUID } from 'node:crypto'
import { options } from '../src/config.js'
import { createService } from '../src/service.js'
import { mappingVersion } from '../src/layout.js'

test('live mode fails closed without infrastructure and credentials', () => {
  assert.throws(() => options({ SB_MODE: 'bridge' }))
  assert.throws(() => options({ SB_MODE: 'production' }))
  assert.throws(() => options({ SB_RULES: '{"turnSeconds":0}' }))
})
test('independent credential boundaries, async payment, device expiry and verified refund', async (t) => {
  const box = 'LAB-01',
    key = randomUUID(),
    gateway = randomUUID()
  let now = Date.now()
  const cfg = options({
    SB_MODE: 'bridge',
    WX_APPID: 'fixture',
    WX_SECRET: 'fixture',
    SB_PEOPLE: JSON.stringify([
      { id: 'staff', openid: 'operator', staff: true },
      { id: 'user', openid: 'buyer' },
    ]),
    SB_BOXES: JSON.stringify([{ id: box, key, mapping: mappingVersion, name: 'Test' }]),
    SB_GATEWAY_KEY: gateway,
  })
  const service = createService(cfg, ':memory:', () => now)
  t.after(() => service.close())
  t.mock.method(globalThis, 'fetch', async (url) => ({
    json: async () => ({ openid: new URL(url).searchParams.get('js_code') }),
  }))
  const as = async (code) => {
    const { token } = await service.login({ code })
    return {
      act: (action, p = {}) => service.action(token, { box, action, ...p }, randomUUID()),
      state: () => service.state(token, box),
    }
  }
  await assert.rejects(as('not-enrolled'))
  const staff = await as('operator'),
    user = await as('buyer')
  const device = (p = {}) => service.bridge(key, { box, mapping: mappingVersion, action: 'poll', ...p })
  const payment = (p) => service.bridge(gateway, p)
  assert.throws(() => user.act('join'))
  assert.throws(() => device({ mapping: 'wrong' }))
  assert.throws(() => payment({ action: 'poll' }))
  assert.throws(() => device({ action: 'jobs' }))
  device()
  const move = staff.act('stock', { cell: 'A01', price: 500, title: '线' })
  const cmd = device().command
  assert.equal(cmd.id, move.move)
  assert.equal(device().command, null)
  const report = { ...cmd, action: 'feedback' }
  assert.throws(() => device({ ...report, event: 'closed' }))
  assert.throws(() => device({ ...report, event: 'open', cell: 'B01' }))
  device({ ...report, event: 'open' })
  device({ ...report, event: 'open' })
  assert.throws(() => staff.act('demoClose', move))
  device({ ...report, event: 'closed' })
  staff.act('confirm', move)
  const ticket = user.act('join'),
    item = service.public().boxes[0].items[0].id
  const q = user.act('quote', { ...ticket, item })
  const order = user.act('order', { ...ticket, item, total: q.total, confirm: true, quote: q.id })
  user.act('pay', { ...ticket, ...order, total: q.total })
  const job = payment({ action: 'jobs' })[0]
  assert.equal(job.amount, 500)
  const result = {
    action: 'settle',
    id: job.id,
    amount: job.amount,
    ref: 'charge-1',
    result: 'success',
  }
  assert.throws(() => payment({ ...result, amount: 1 }))
  assert.throws(() => user.act('pick', { ...ticket, ...order }))
  now += 600000
  device()
  assert.equal(user.state().queue.ahead, 0)
  payment(result)
  payment(result)
  assert.equal(user.state().orders[0].state, 'paid')
  user.act('pick', { ...ticket, ...order })
  const pick = device().command
  now += 16000
  service.poll()
  assert.equal(user.state().move.state, 'unknown')
  assert.equal(device().command, null)
  device({ ...pick, action: 'feedback', event: 'failed' })
  user.act('help', { ...order, kind: 'pickup', reason: '未交付' })
  const caseId = staff.state().ops.cases[0].id
  staff.act('resolve', { caseId, result: 'refund', reason: '已核实' })
  const refund = payment({ action: 'jobs' })[0]
  assert.equal(refund.kind, 'refund')
  assert.equal(user.state().orders[0].state, 'refunding')
  assert.equal(user.state().queue.ahead, 0)
  payment({ ...result, id: refund.id, ref: 'refund-1' })
  payment(result)
  assert.equal(user.state().queue, null)
  assert.equal(user.state().orders[0].state, 'refunded')
  assert.throws(() => user.act('pick', { ...ticket, ...order }))
})
