const cellsService = require('../../services/cells')

Page({
  data: {
    cells: [],
    draftId: 0,
    draftOccupied: false,
    draftName: '',
    draftPrice: '',
  },

  onShow() {
    this.refresh()
  },

  refresh(draftId) {
    const activeId = draftId == null ? this.data.draftId : draftId
    const cells = cellsService.loadCells().map((cell) => ({
      ...cell,
      empty: cellsService.isEmpty(cell),
      label: cellsService.isEmpty(cell) ? '空' : cell.name,
      priceYuan: cellsService.formatYuan(cell.price),
      active: cell.id === activeId,
    }))
    this.setData({ cells })
  },

  onPick(e) {
    const id = Number(e.currentTarget.dataset.id)
    const cell = cellsService.loadCells().find((item) => item.id === id)
    if (!cell) return
    this.setData({
      draftId: id,
      draftOccupied: !cellsService.isEmpty(cell),
      draftName: cell.name,
      draftPrice: cell.price ? cellsService.formatYuan(cell.price) : '',
    })
    this.refresh(id)
  },

  onToggle(e) {
    this.setData({ draftOccupied: !!e.detail.value })
  },

  onName(e) {
    this.setData({ draftName: e.detail.value })
  },

  onPrice(e) {
    this.setData({ draftPrice: e.detail.value })
  },

  onSave() {
    const id = this.data.draftId
    if (!id) return

    const name = (this.data.draftName || '').trim()
    const yuan = Number(this.data.draftPrice)
    const occupied = this.data.draftOccupied

    if (occupied && !name) {
      wx.showToast({ title: '有货时要填写名称', icon: 'none' })
      return
    }
    const priceBlank = String(this.data.draftPrice).trim() === ''
    if (occupied && (priceBlank || !Number.isFinite(yuan) || yuan < 0)) {
      wx.showToast({ title: '请填写价格', icon: 'none' })
      return
    }

    const price = priceBlank || !Number.isFinite(yuan) || yuan < 0 ? 0 : Math.round(yuan * 100)
    cellsService.updateCell({
      id,
      name,
      price,
      occupied,
    })
    wx.showToast({ title: '已保存', icon: 'success' })
    this.refresh()
  },
})
