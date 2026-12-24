import { doors, demoStock } from './layout.js'
import { id } from './store.js'

export const demoPeople = [
  { id: 'lin', name: '林同学' },
  { id: 'chen', name: '陈同学' },
  { id: 'xu', name: '许同学' },
  { id: 'staff', name: '值班员', staff: true },
]
export const demoBoxes = [
  { id: 'SB26-001', name: '食堂路口' },
  { id: 'SB26-002', name: '图书馆' },
]
// All numbers below are configurable trial values, not confirmed operating policy.
export const defaults = {
  initial: 100,
  limit: 60,
  penalty: 15,
  graceMinutes: 0,
  maxHours: 24,
  turnSeconds: 180,
  paySeconds: 180,
  quoteSeconds: 120,
  noticeMinutes: 30,
  openHour: 0,
  closeHour: 24,
  timezone: 'Asia/Shanghai',
  version: 'trial-1',
}
export function init(s, config, now) {
  for (const p of config.people) {
    if (!s.people.some((u) => u.id === p.id)) s.people.push({ id: p.id, score: config.rules.initial })
  }
  for (const b of config.boxes) {
    if (s.boxes.some((x) => x.id === b.id)) continue
    s.boxes.push({
      id: b.id,
      name: b.name,
      seq: 0,
      seen: config.physical ? 0 : config.demo ? now : 0,
      blocked: [],
      paused: false,
    })
    if (!config.demo || b.id !== demoBoxes[0].id) continue
    for (const [cell, title, price, icon, rent] of config.demoStock ?? demoStock) {
      const door = (config.doors ?? doors).find((d) => d.id === cell)
      if (!door) continue
      const peer = cell.startsWith('T')
      s.items.push({
        id: id(),
        box: b.id,
        owner: peer ? 'xu' : 'staff',
        peer,
        cell,
        title,
        price,
        icon,
        category: peer ? '同学闲置' : '校园用品',
        condition: peer ? '九成新' : '',
        description: peer ? '个人闲置，使用正常，取货前请核对实物。' : '校园服务站提供',
        asset: rent ? 'SB-' + cell : '',
        rent: !!rent,
        state: 'ready',
        revision: 1,
        created: now,
        size: door.size,
      })
    }
  }
}
export function options(env = process.env) {
  const mode = env.SB_MODE || 'demo'
  if (!['demo', 'bridge'].includes(mode)) throw Error('未知模式')
  const demo = mode === 'demo'
  const people = demo ? demoPeople : JSON.parse(env.SB_PEOPLE || '[]')
  const boxes = demo ? demoBoxes : JSON.parse(env.SB_BOXES || '[]')
  const rules = { ...defaults, ...JSON.parse(env.SB_RULES || '{}') }
  if (
    !people.length ||
    !boxes.length ||
    new Set(people.map((x) => x.id)).size !== people.length ||
    new Set(boxes.map((x) => x.id)).size !== boxes.length ||
    boxes.some((x) => !/^[-A-Z0-9_]{4,32}$/.test(x.id)) ||
    Object.entries(defaults).some(
      ([k, v]) => typeof v === 'number' && (!Number.isSafeInteger(rules[k]) || rules[k] < 0)
    ) ||
    !rules.maxHours ||
    !rules.turnSeconds ||
    !rules.paySeconds ||
    !rules.quoteSeconds ||
    rules.closeHour > 24 ||
    rules.openHour >= rules.closeHour
  )
    throw Error('请检查用户、柜号或运营规则')
  if (
    !demo &&
    (!env.WX_APPID ||
      !env.WX_SECRET ||
      !env.SB_GATEWAY_KEY ||
      env.SB_GATEWAY_KEY.length < 32 ||
      people.some((p) => !p.openid) ||
      new Set(people.map((p) => p.openid)).size !== people.length ||
      boxes.some((b) => !b.key || b.key.length < 32 || !b.mapping) ||
      new Set([env.SB_GATEWAY_KEY, ...boxes.map((b) => b.key)]).size !== boxes.length + 1)
  ) {
    throw Error('缺少正式身份、独立设备凭证、映射版本或支付网关配置')
  }
  return {
    demo,
    people,
    boxes,
    rules,
    appId: env.WX_APPID,
    secret: env.WX_SECRET,
    gateway: env.SB_GATEWAY_KEY,
    demoPin: env.SB_DEMO_PIN || '260026',
  }
}
