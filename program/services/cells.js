/**
 * 30 格柜子的本地数据。管理端和用户端读同一份。
 * 首次打开写入的物品只是演示，不是真实库存。管理端改过之后以本地存储为准。
 */
const STORAGE_KEY = 'sharebox_cells'
const CELL_COUNT = 30

const DEMO = {
  1: { name: '笔盒', price: 800 },
  2: { name: '充电线', price: 1200 },
  7: { name: '便利贴', price: 300 },
  8: { name: '中性笔', price: 200 },
  13: { name: '橡皮', price: 150 },
  14: { name: '便签本', price: 500 },
  19: { name: '数据线', price: 1500 },
  20: { name: '笔袋', price: 1000 },
  25: { name: '尺子', price: 300 },
  26: { name: '修正带', price: 400 },
}

function seed() {
  const cells = []
  for (let id = 1; id <= CELL_COUNT; id += 1) {
    const demo = DEMO[id]
    cells.push({
      id,
      name: demo ? demo.name : '',
      price: demo ? demo.price : 0,
      occupied: !!demo,
    })
  }
  return cells
}

function normalize(raw) {
  const byId = {}
  ;(Array.isArray(raw) ? raw : []).forEach((cell) => {
    if (cell && cell.id >= 1 && cell.id <= CELL_COUNT) byId[cell.id] = cell
  })

  const cells = []
  for (let id = 1; id <= CELL_COUNT; id += 1) {
    const cell = byId[id] || {}
    const name = String(cell.name || '').trim()
    const price = Math.max(0, Math.round(Number(cell.price) || 0))
    cells.push({
      id,
      name,
      price,
      occupied: !!cell.occupied && name.length > 0,
    })
  }
  return cells
}

function loadCells() {
  let stored = null
  try {
    stored = wx.getStorageSync(STORAGE_KEY)
  } catch (e) {
    stored = null
  }
  if (!Array.isArray(stored) || stored.length === 0) {
    const cells = seed()
    saveCells(cells)
    return cells
  }
  return normalize(stored)
}

function saveCells(cells) {
  const next = normalize(cells)
  try {
    wx.setStorageSync(STORAGE_KEY, next)
  } catch (e) {
    // 存储失败时仍把规范化后的数据交回页面
  }
  return next
}

function isEmpty(cell) {
  return !cell || !cell.occupied || !String(cell.name || '').trim()
}

function formatYuan(cents) {
  const yuan = (Number(cents) || 0) / 100
  return yuan.toFixed(2)
}

function clearCell(id) {
  const cells = loadCells().map((cell) => {
    if (cell.id !== id) return cell
    return { id, name: '', price: 0, occupied: false }
  })
  return saveCells(cells)
}

function updateCell(patch) {
  const cells = loadCells().map((cell) => {
    if (cell.id !== patch.id) return cell
    return {
      id: cell.id,
      name: String(patch.name || '').trim(),
      price: Math.max(0, Math.round(Number(patch.price) || 0)),
      occupied: !!patch.occupied,
    }
  })
  return saveCells(cells)
}

module.exports = {
  CELL_COUNT,
  loadCells,
  saveCells,
  isEmpty,
  formatYuan,
  clearCell,
  updateCell,
}
