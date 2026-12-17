// Optional build check using the installed WeChat toolchain (no login/upload).
import { execFileSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { resolve } from 'node:path'
import { strict as assert } from 'node:assert'
import { runInNewContext } from 'node:vm'
import { createService } from '../../backend/src/service.js'
import { options } from '../../backend/src/config.js'
import { display } from '../miniprogram/pages/main/model.js'
const bin =
  process.env.WX_BIN ||
  '/Applications/wechatwebdevtools.app/Contents/Resources/app.asar.unpacked/node_modules/wcc-exec'
const cwd = fileURLToPath(new URL('../miniprogram/', import.meta.url))
const files = ['main', 'ops', 'personal', 'sheets'].map((name) => './pages/main/' + name + '.wxml')
const compile = (name, files) => execFileSync(resolve(bin, name), files, { cwd, encoding: 'utf8' })
const js = compile('wcc', files)
assert(compile('wcsc', ['./app.wxss']).length > 0)
const render = runInNewContext(js + '; $gwx("./pages/main/main.wxml")', { window: {}, console })
const cfg = options({})
const svc = createService(cfg)
const token = (await svc.login({ account: 'staff', pin: cfg.demoPin })).token
const v = svc.state(token, cfg.boxes[0].id)
const data = { v, ...display(v, 0, '', '') }
for (const [tab, label] of Object.entries({
  shop: '黑色中性笔',
  grid: 'T06',
  tools: '现场补货',
  sell: '发布闲置',
  user: '信誉分',
})) {
  const out = JSON.stringify(render({ ...data, tab }))
  assert(out.includes(label), tab)
}
const picker = JSON.stringify(render({ ...data, sheet: 'choose', form: { size: 'small' } }))
assert(picker.includes('打开 T05 存入'))
assert(picker.includes('食堂路口'))
assert(picker.includes('图书馆'))
const registration = JSON.stringify(render({
  ...data,
  sheet: 'form',
  form: { mode: 'draft', size: 'small', cabinet: 'SB26-001', depositCell: 'T05' },
}))
assert(registration.includes('选择出售的柜体和格口'))
assert(registration.includes('打开 T05 存入'))
assert(!registration.includes('打开 T03 存入'))
svc.close()
console.log('WXML + WXSS, five compiled views and the deposit picker passed')
