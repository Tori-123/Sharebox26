// Optional local UI regression. Launches a private in-memory instance, never touches demo data.
import { createRequire } from 'node:module'
import { once } from 'node:events'
import { strict as assert } from 'node:assert'
import { options } from '../../backend/src/config.js'
import { createService } from '../../backend/src/service.js'
import { server } from '../../backend/src/server.js'

const { chromium } = createRequire(import.meta.url)('playwright')
const cfg = options({})
cfg.people = cfg.people.map((person) =>
  person.staff ? { ...person, boxes: ['SB26-001'] } : person
)
const svc = createService(cfg)
const app = server(cfg, svc)
app.listen(0, '127.0.0.1')
await once(app, 'listening')
const host = 'http://127.0.0.1:' + app.address().port
const browser = await chromium.launch({ channel: 'chrome', headless: true })
const errors = []
async function device(scene) {
  const page = await browser.newPage({ viewport: { width: 410, height: 915 } })
  page.setDefaultTimeout(4500)
  page.on('pageerror', (e) => errors.push(e.message))
  page.on('response', (r) => {
    if (r.status() >= 400) errors.push(r.url())
  })
  page.on('dialog', (dialog) => dialog.accept('现场已核实'))
  await page.goto(host + '/preview/' + (scene ? '?scene=' + encodeURIComponent(scene) : ''))
  const frame = page.frameLocator('iframe')
  await frame.locator(scene ? '.board' : '.product').first().waitFor()
  return [page, frame]
}
const click = (f, s) => f.getByText(s, { exact: true }).first().click()
const shot = async (p, name) => {
  if (process.env.SHOTS) {
    if (p.frames()[1]) await p.frameLocator('iframe').locator('aside').waitFor({ state: 'hidden' })
    await p.screenshot({ path: process.env.SHOTS + '/' + name + '.png' })
  }
}
try {
  const operatorLogin = await fetch(host + '/api/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ account: 'staff', pin: cfg.demoPin }),
  })
  const { token: operatorToken } = await operatorLogin.json()
  const operatorHeader = { Authorization: 'Bearer ' + operatorToken }
  const userState = await fetch(host + '/api/state?box=SB26-001', { headers: operatorHeader })
  assert.equal((await userState.json()).ops, undefined)
  const adminState = await fetch(host + '/api/ops/state?box=SB26-001', { headers: operatorHeader })
  assert(Array.isArray((await adminState.json()).ops.items))
  assert.equal((await fetch(host + '/api/ops/state?box=SB26-002', { headers: operatorHeader })).status, 403)
  const visitorLogin = await fetch(host + '/api/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ account: 'lin' }),
  })
  const { token: visitorToken } = await visitorLogin.json()
  const visitorHeader = { Authorization: 'Bearer ' + visitorToken, 'Content-Type': 'application/json' }
  assert.equal((await fetch(host + '/api/ops/state?box=SB26-001', { headers: visitorHeader })).status, 403)
  assert.equal((await fetch(host + '/api/ops/action', {
    method: 'POST',
    headers: visitorHeader,
    body: JSON.stringify({ box: 'SB26-001', action: 'stock' }),
  })).status, 403)
  assert.equal((await fetch(host + '/website/index.html')).status, 404)
  const [, observer] = await device()
  const [a, one] = await device(),
    [b, two] = await device()
  await shot(a, 'shop')
  await click(one, '柜体')
  await shot(a, 'grid')
  await click(one, '首页')
  await two.locator('.chip').click()
  await two.locator('.menu').filter({ hasText: '陈同学' }).click()
  await two.locator('.chip').filter({ hasText: '陈同学' }).waitFor()
  await click(one, '模拟扫柜体码')
  await click(two, '模拟扫柜体码')
  await two.getByText('前方还有 1 人').waitFor()
  await shot(b, 'queue')
  await click(one, '黑色中性笔')
  assert.equal(await one.locator('.actioncard').count(), 0)
  await click(one, '核对订单')
  await click(one, '确认费用并下单')
  await click(one, '柜体')
  await click(one, 'A05')
  await click(one, '确认开门取物')
  await click(one, '模拟关门')
  await two.getByText('前方还有 1 人').waitFor()
  await click(one, '确认已取走物品')
  await two.locator('.queue').getByText('轮到你了').waitFor()
  await observer.getByText('黑色中性笔').waitFor({ state: 'hidden', timeout: 5000 })
  assert.equal(await two.locator('.product').filter({ hasText: '黑色中性笔' }).count(), 0)
  await click(two, '退出排队')
  const [scanPage, scanned] = await device('bc=SB26-001')
  assert.equal(await scanned.locator('.door').count(), 26)
  assert.equal(await scanned.locator('.actioncard').count(), 0)
  await scanned.getByText('轮到你了', { exact: true }).waitFor()
  await click(scanned, '退出排队')
  await scanPage.close()
  await click(one, '首页')
  await click(one, '晴雨折叠伞')
  await click(one, '＋')
  await click(one, '计算租金')
  await shot(a, 'rent')
  await click(one, '确认费用并下单')
  await click(one, '开门取物')
  await click(one, '模拟关门')
  await click(one, '确认已取走物品')
  await click(one, '柜体')
  await click(one, 'B01')
  assert.equal(await one.locator('.actioncard').count(), 0)
  await click(one, '确认开门归还')
  await click(one, '模拟关门')
  await click(one, '确认已归还物品')
  await one.getByText('待验收', { exact: true }).waitFor()
  await one.locator('.chip').click()
  await one.locator('.menu').filter({ hasText: '值班员' }).click()
  await one.locator('[data-field=pin]').fill(cfg.demoPin)
  await click(one, '进入运营工作台')
  await click(one, '运营')
  await shot(a, 'ops')
  await click(one, '合格再租')
  await one.getByText('合格再租').waitFor({ state: 'hidden' })
  await click(one, '＋ 现场补货')
  await one.locator('[data-field=title]').fill('测试铅笔')
  await one.locator('[data-field=price]').fill('3.25')
  await one.locator('.sheet .btn').filter({ hasText: '放入' }).click()
  await click(one, '模拟关门')
  await click(one, '确认已放入物品')
  await observer.getByText('测试铅笔').waitFor({ timeout: 5200 })
  await two.locator('.navlink').filter({ hasText: '同学交易' }).click()
  await click(two, '＋ 发布闲置')
  assert.match(await two.locator('.cabinet-option').filter({ hasText: 'SB26-001' }).innerText(), /2 个空格/)
  assert.match(await two.locator('.cabinet-option').filter({ hasText: 'SB26-002' }).innerText(), /4 个空格/)
  await two.locator('[data-field=title]').fill('测试书签')
  await two.locator('[data-field=condition]').fill('全新')
  await two.locator('[data-field=price]').fill('2.50')
  await click(two, '保存草稿')
  await click(two, '到柜存入')
  const firstCabinet = two.locator('.deposit-cabinet').filter({ hasText: 'SB26-001' })
  assert.equal(await firstCabinet.getByText('打开 T03 存入', { exact: true }).count(), 0)
  assert.equal(await firstCabinet.getByText('打开 T04 存入', { exact: true }).count(), 0)
  assert.equal(await firstCabinet.getByText('打开 T05 存入', { exact: true }).count(), 1)
  await click(two, '打开 T05 存入')
  await click(two, '模拟关门')
  await click(two, '确认已放入物品')
  await click(one, '库存和审核')
  await click(one, '实物核对上架')
  await observer.getByText('测试书签').waitFor({ timeout: 5200 })
  await click(two, '撤回取走')
  await click(two, '模拟关门')
  await click(two, '确认已撤回物品')
  await observer.getByText('测试书签').waitFor({ state: 'hidden', timeout: 5200 })
  await click(two, '＋ 发布闲置')
  await two.locator('[data-field=title]').fill('跨柜存入测试')
  await two.locator('[data-field=condition]').fill('全新')
  await two.locator('[data-field=price]').fill('3.00')
  await two.locator('.cabinet-option').filter({ hasText: 'SB26-001' }).click()
  assert.equal(await two.locator('.registration-cells').getByText('T03', { exact: true }).count(), 0)
  await two.locator('.cabinet-option').filter({ hasText: 'SB26-002' }).click()
  await click(two.locator('.registration-cells'), 'T03')
  assert.equal(await two.locator('.deposit-cabinet').count(), 0)
  await click(two, '打开 T03 存入')
  await two.locator('.top').getByText('图书馆', { exact: false }).waitFor()
  await click(two, '模拟关门')
  await click(two, '确认已放入物品')
  await two.getByText('待审核', { exact: true }).waitFor()
  assert.deepEqual(errors, [])
  console.log(
    'PASS: two buyers, public sync, rent, return, operator inspection, stocking, listing and withdrawal'
  )
} catch (e) {
  console.error(errors)
  for (const p of browser.contexts().flatMap((c) => c.pages())) {
    if (p.frames()[1]) console.log((await p.frames()[1].locator('body').innerText()).slice(0, 550))
  }
  throw e
} finally {
  await browser.close()
  app.close()
  svc.close()
}
