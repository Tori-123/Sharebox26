import { id } from './store.js'
import { byId, check, cancel, release } from './core.js'

// The optional bridge speaks to a trusted merchant integration. The app cannot
// declare a payment successful. Provider notifications are keyed by job ID.
export function request(s, cfg, now, o, kind) {
  check(!s.jobs.some((j) => j.order === o.id && !j.done), '正在处理，请勿重复提交')
  const job = { id: id(), kind, order: o.id, amount: o.total, created: now, payRef: o.payRef }
  o.state = kind === 'charge' ? 'paying' : 'refunding'
  s.jobs.push(job)
  if (cfg.demo)
    settle(s, now, { id: job.id, amount: o.total, result: 'success', ref: 'DEMO-' + job.id })
}
export function settle(s, now, p) {
  const job = byId(s.jobs, p.id)
  check(job && job.amount === p.amount, '渠道金额或单号不匹配')
  if (job.done) {
    check(job.result === p.result && job.ref === p.ref, '同一单号返回冲突结果')
    return
  }
  const o = byId(s.orders, job.order)
  if (p.result === 'prepared') {
    check(job.kind === 'charge' && o.state === 'paying')
    const fields = ['timeStamp', 'nonceStr', 'package', 'signType', 'paySign']
    check(
      fields.every((k) => typeof p.params?.[k] === 'string' && p.params[k]),
      '支付参数不完整'
    )
    o.payArgs = Object.fromEntries(fields.map((k) => [k, p.params[k]]))
    return
  }
  check(
    ['success', 'cancelled'].includes(p.result) && typeof p.ref === 'string' && p.ref,
    '缺少渠道核实结果'
  )
  check(!s.jobs.some((j) => j.ref === p.ref), '渠道流水已使用')
  if (job.kind === 'charge') {
    check(o.state === 'paying')
    delete o.payArgs
    if (p.result === 'success') {
      o.state = 'paid'
      o.paid = now
      o.payRef = p.ref
    } else cancel(s, o, now) // only after the gateway verifies a terminal non-payment
  } else {
    check(o.state === 'refunding' && p.result === 'success', '退款待渠道确认')
    o.state = 'refunded'
    o.refundRef = p.ref
    o.finished = now
    byId(s.items, o.item).state = 'ready'
    release(s, o, now)
  }
  job.ref = p.ref
  job.done = now
  job.result = p.result
}
