const cellsService = require('../../services/cells')

const OPEN_SECONDS = 3

Page({
  data: {
    cells: [],
    selected: null,
    openingId: 0,
    secondsLeft: 0,
  },

  onShow() {
    if (this.openingId) return
    this.refresh()
  },

  onUnload() {
    this.finishOpen()
  },

  refresh() {
    const openingId = this.data.openingId
    const cells = cellsService.loadCells().map((cell) => this.decorate(cell, openingId))
    this.setData({ cells })
  },

  decorate(cell, openingId) {
    const empty = cellsService.isEmpty(cell)
    return {
      ...cell,
      empty,
      open: cell.id === openingId,
      priceYuan: cellsService.formatYuan(cell.price),
      label: empty ? '空' : cell.name,
    }
  },

  onCellTap(e) {
    if (this.openingId) return
    const id = Number(e.currentTarget.dataset.id)
    const cell = this.data.cells.find((item) => item.id === id)
    if (!cell) return
    this.setData({ selected: cell })
  },

  onCloseSheet() {
    if (this.openingId) return
    this.setData({ selected: null })
  },

  onBuy() {
    const selected = this.data.selected
    if (!selected || selected.empty || this.openingId) return
    this.startOpen(selected.id)
  },

  startOpen(id) {
    const cells = this.data.cells.map((cell) => ({
      ...cell,
      open: cell.id === id,
    }))
    this.openingId = id
    this.remain = OPEN_SECONDS
    this.setData({
      openingId: id,
      secondsLeft: OPEN_SECONDS,
      cells,
    })
    this.timer = setInterval(() => {
      this.remain -= 1
      if (this.remain <= 0) {
        this.finishOpen()
        return
      }
      this.setData({ secondsLeft: this.remain })
    }, 1000)
  },

  finishOpen() {
    if (this.timer) {
      clearInterval(this.timer)
      this.timer = null
    }
    const id = this.openingId
    if (!id) return
    this.openingId = 0
    cellsService.clearCell(id)
    const cells = cellsService.loadCells().map((cell) => this.decorate(cell, 0))
    this.setData({
      cells,
      selected: null,
      openingId: 0,
      secondsLeft: 0,
    })
  },

  goAdmin() {
    if (this.openingId) return
    wx.navigateTo({ url: '/pages/admin/admin' })
  },
})
