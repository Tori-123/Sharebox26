import { readFileSync } from 'node:fs'
import { strict as assert } from 'node:assert'

const layout = JSON.parse(readFileSync(new URL('./layout.json', import.meta.url)))
export const mappingVersion = layout.mapping
export const doors = layout.doors
assert.equal(doors.length, 26)
assert.equal(new Set(doors.map((x) => x.id)).size, 26)

// Only fixtures. No customer data, payment credentials or real cabinet IDs.
export const demoStock = [
  ['A09', '一次性口罩', 150, 'mask'],
  ['A10', '几何尺套装', 650, 'ruler'],
  ['A11', '方格便利贴', 350, 'notes'],
  ['A12', '32GB U 盘', 1500, 'usb'],
  ['A05', '黑色中性笔', 250, 'pen'],
  ['A06', '铅笔橡皮套装', 400, 'pencil'],
  ['A07', '便携充电宝', 200, 'battery', true],
  ['A01', 'Type-C 充电线', 900, 'cable'],
  ['A02', '科学计算器', 150, 'calc', true],
  ['A04', '便携纸巾', 200, 'tissue'],
  ['T03', '复古随身听', 3200, 'player'],
  ['T04', '彩色荧光笔', 800, 'pencil'],
  ['T01', '几何练习册', 1000, 'book'],
  ['B01', '晴雨折叠伞', 100, 'umbrella', true],
  ['B03', '轻便折叠伞', 100, 'umbrella', true],
  ['C03', 'B5 方格本', 850, 'book'],
  ['C01', 'A5 横线本', 600, 'notes'],
]
