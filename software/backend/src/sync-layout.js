// Build a compact cabinet contract so the software directory can be copied on its own.
import { readFileSync, writeFileSync } from 'node:fs'
import { strict as assert } from 'node:assert'
function design(file) {
  return JSON.parse(readFileSync(new URL('../../../hardware/deliverables/' + file, import.meta.url)))
}
const layout = design('H01-layout/layout-model.json')
const mapping = design('H03-lock-control/channel-map.json')
assert.equal(mapping.layout_version, layout.version)
assert.equal(mapping.max_concurrent_energized_locks, 1)
assert.equal(mapping.reserved_channels.length, 6)
assert(mapping.reserved_channels.every((x) => !x.enabled))
const pin = (x) => x.node_id + '/' + x.channel
assert.equal(new Set([...mapping.cells, ...mapping.reserved_channels].map(pin)).size, 32)
const doors = layout.cells
  .sort((a, b) => b.z - a.z || a.x - b.x)
  .map((c) => {
    const m = mapping.cells.find((x) => x.cell_id === c.id)
    assert(m && m.zone === c.zone)
    return { id: c.id, zone: c.zone, size: c.module_width > 400 ? 'large' : 'small', row: c.z }
  })
assert.equal(doors.length, 26)
assert.equal(new Set(doors.map((x) => x.id)).size, 26)
const target = new URL('./layout.json', import.meta.url)
const json =
  JSON.stringify({ version: layout.version, mapping: mapping.mapping_version, doors }, null, 2) + '\n'
if (process.argv.includes('--write')) writeFileSync(target, json)
else assert.equal(readFileSync(target, 'utf8'), json, 'H01/H03 更新，请核实布局后重新生成')
console.log('H01 + H03 verified:', doors.map((x) => x.id).join(' '))
