const { api, call, key, parseCode } = require('../../client')
const { display, money, date } = require('./model')
const tabs = [
  { id: 'shop', name: '首页' },
  { id: 'grid', name: '柜体' },
  { id: 'sell', name: '同学交易' },
  { id: 'user', name: '我的' },
  { id: 'tools', name: '运营' },
]
const empty = {
  v: null,
  me: null,
  ops: null,
  opsSection: 'tasks',
  sheet: '',
  form: {},
  quote: null,
  selected: null,
  move: null,
  queue: null,
  active: null,
  due: null,
  items: [],
  orders: [],
  sales: [],
  scores: [],
  owned: [],
  cases: [],
  cells: [],
  rows: [],
  available: [],
  tab: 'shop',
  filter: 0,
  query: '',
  pin: '',
}
const confirm = (title, content) =>
  call('showModal', { title, content, confirmColor: '#5343d9' }).then((r) => r.confirm)
const notice = (title) => wx.showToast({ title, icon: 'none', duration: 2200 })
function priceInCents(price) {
  if (!/^\d+(\.\d{1,2})?$/.test(price)) throw Error('请填写正确的价格')
  return Math.round(Number(price) * 100)
}
async function reason(title) {
  const r = await call('showModal', {
    title,
    editable: true,
    placeholderText: '请填写具体情况或核实依据',
    confirmColor: '#5343d9',
  })
  if (!r.confirm) return ''
  if (!r.content || !r.content.trim()) throw Error('请填写说明')
  return r.content.trim()
}
Page({
  data: {
    ...empty,
    tabs,
    ready: false,
    demo: false,
    physical: false,
    bench: null,
    delayLeft: 0,
    error: '',
    busy: false,
    filters: ['全部', '购买', '租借', '同学交易'],
    hours: 1,
    box: '',
    selectedId: '',
    accounts: [],
    staffLogin: false,
    profile: 'orders',
  },
  onLoad(opts) {
    this.sequence = 0
    this.operatorPreview = opts.operatorPreview === true
    const cabinetCode = opts.bc || opts.scene || opts.boxCode || opts.q
    this.nextBox = parseCode(cabinetCode)
    if (cabinetCode && !this.nextBox) notice('无法识别柜体二维码')
    this.start()
  },
  onShow() {
    if (this.data.me) this.refresh()
    else this.start()
    clearInterval(this.timer)
    this.timer = setInterval(() => {
      if (this.data.me && !this.data.busy) this.refresh()
    }, 2500)
  },
  onHide() {
    clearInterval(this.timer)
  },
  onUnload() {
    this.onHide()
    this.sequence++
  },
  async onPullDownRefresh() {
    if (this.data.me) await this.refresh()
    else await this.start()
    wx.stopPullDownRefresh()
  },
  async start() {
    if (this.starting) return
    this.starting = true
    try {
      const config = await api('config')
      const box = this.nextBox || wx.getStorageSync('sb-box') || config.first
      this.setData({
        ready: true,
        demo: config.demo,
        physical: !!config.physical,
        accounts: config.accounts,
        box,
        error: '',
        first: config.first,
      })
      if (config.physical || (config.demo && this.operatorPreview)) {
        if (wx.getStorageSync('sb-token')) await this.refresh()
        if (this.data.me?.staff) {
          this.setData({ tab: 'tools' })
          await this.refresh()
        } else {
          this.setData({ sheet: 'accounts', staffLogin: true })
        }
      } else if (!wx.getStorageSync('sb-token')) await this.login(config.demo ? 'lin' : null)
      else await this.refresh()
    } catch (e) {
      this.showError(e)
    } finally {
      this.starting = false
    }
  },
  async login(account, pin) {
    const data = this.data.demo || this.data.physical ? { account, pin } : { code: (await call('login')).code }
    const res = await api('login', data)
    wx.setStorageSync('sb-token', res.token)
    this.sequence++
    this.setData({ ...empty, selectedId: '', staffLogin: false, error: '', profile: 'orders' })
    const openedFromCabinet = Boolean(this.nextBox)
    await this.refresh()
    if (!openedFromCabinet && this.data.me && this.data.me.staff) {
      this.setData({ tab: 'tools' })
      await this.refresh()
    }
  },
  showError(e) {
    if (e.code === 401) {
      this.sequence++
      wx.removeStorageSync('sb-token')
      this.setData({ ...empty, selectedId: '' })
    }
    this.setData({ error: e.message || '连接失败，请重试' })
  },
  async refresh() {
    const seq = ++this.sequence
    const box = this.data.box
    try {
      const useOperations = this.data.tab === 'tools' && this.data.me?.staff
      let v
      try {
        v = await api((useOperations ? 'ops/state' : 'state') + '?box=' + encodeURIComponent(box))
      } catch (e) {
        if (!useOperations || e.code !== 403) throw e
        v = await api('state?box=' + encodeURIComponent(box))
        if (seq === this.sequence) this.setData({ tab: 'shop' })
      }
      if (seq !== this.sequence) return
      const becameFirst = this.data.queue && this.data.queue.ahead && v.queue && !v.queue.ahead
      const failed =
        v.lastMove &&
        v.lastMove.state === 'failed' &&
        this.data.move &&
        v.lastMove.id === this.data.move.id
      wx.setStorageSync('sb-box', box)
      this.render(v)
      if (this.data.physical && v.me?.staff) {
        try {
          this.setData({ bench: await api('bench/state') })
        } catch {
          this.setData({ bench: null })
        }
      }
      if (becameFirst) notice('轮到你了，库存已更新')
      if (failed) notice('未取到物品可在订单中登记')
      if (this.nextBox === box) {
        this.nextBox = ''
        this.setData({ tab: 'grid' })
        if (!v.queue && !v.me.limited && !v.me.staff && v.online) {
          try {
            await this.send('join')
            await this.refresh()
          } catch (e) {
            if (e.code === 401) this.showError(e)
            else notice(e.message)
          }
        }
      }
    } catch (e) {
      if (seq !== this.sequence) return
      if (e.code === 404 && box !== this.data.first) {
        this.nextBox = ''
        this.setData({ box: this.data.first })
        notice('未找到该柜号')
        return this.refresh()
      }
      this.showError(e)
    }
  },
  render(v = this.data.v) {
    if (!v) return
    const d = this.data
    const model = display(v, d.filter, d.query, d.selectedId)
    if (
      d.quote &&
      (!model.selected || d.quote.revision !== model.selected.revision || d.quote.expires <= v.now)
    )
      model.quote = null
    if (model.move && d.sheet !== 'accounts') model.sheet = ''
    if (d.sheet === 'form' && d.form.mode === 'draft' && d.form.cabinet) {
      const cabinet = v.depositBoxes[d.form.size].find((x) => x.id === d.form.cabinet)
      if (!cabinet) {
        model.form = { ...d.form, cabinet: '', depositCell: '' }
      } else if (d.form.depositCell && !cabinet.cells.some((x) => x.id === d.form.depositCell)) {
        model.form = { ...d.form, depositCell: '' }
      }
    }
    const newMove = model.move && (!d.move || model.move.id !== d.move.id)
    this.setData({ ...model, v, error: '', tabs: tabs.slice(0, v.me.staff ? 5 : 4) })
    if (newMove) wx.pageScrollTo({ scrollTop: 0, duration: 120 })
  },
  input(e) {
    const f = e.currentTarget.dataset.field
    const val = e.detail.value
    if (f === 'query') {
      this.setData({ query: val })
      this.render()
      return
    }
    if (f === 'hours') {
      this.setData({ hours: val, quote: null })
      return
    }
    if (f === 'pin') {
      this.setData({ pin: val })
      return
    }
    this.setData({ form: { ...this.data.form, [f]: val } })
  },
  noop() {},
  async send(action, params = {}) {
    const d = this.data
    const payload = { action, box: d.box, ticket: d.queue ? d.queue.id : '', ...params }
    const fingerprint = JSON.stringify(payload)
    if (!this.last || this.last.body !== fingerprint) this.last = { body: fingerprint, key: key() }
    try {
      const opsActions = ['stock', 'approve', 'reject', 'inspect', 'resolve', 'settle', 'maintenance',
        'pause', 'reconcile', 'staffConfirm', 'edit', 'withdraw', 'resume']
      const route = d.tab === 'tools' && opsActions.includes(action) ? 'ops/action' : 'action'
      const result = await api(route, payload, this.last.key)
      this.last = null
      return result
    } catch (e) {
      if (e.code) this.last = null
      throw e
    }
  },
  async tap(e) {
    if (this.data.busy) return
    this.sequence++
    this.setData({ busy: true })
    let refresh = true
    try {
      refresh = (await this.handle(e.currentTarget.dataset)) !== false
    } catch (e) {
      if (!/cancel/i.test(e.message || '')) notice(e.message || '操作失败')
      if (e.code === 401) this.showError(e)
    } finally {
      if (this.data.me && refresh) await this.refresh()
      this.setData({ busy: false })
    }
  },
  async handle({ act, id, value, kind }) {
    const d = this.data
    const close = () =>
      this.setData({ sheet: '', quote: null, selectedId: '', pin: '', staffLogin: false })
    const profile = () =>
      this.setData({ tab: 'user', sheet: '', profile: 'orders', quote: null, selectedId: '' })
    const post = (action, p) => this.send(action, p)
    const item = d.selected
    const order = d.orders.find((x) => x.id === id)
    if (act === 'retry') {
      await this.start()
      return false
    }
    if (act === 'login') {
      await this.login(id, d.pin)
      return false
    }
    if (act === 'staffLogin') {
      this.setData({ staffLogin: true })
      return false
    }
    if (act === 'logout') {
      await api('logout', {})
      wx.removeStorageSync('sb-token')
      this.setData({ ...empty, selectedId: '', staffLogin: false })
      return false
    }
    if (act === 'close') {
      close()
      return false
    }
    if (act === 'tab') {
      close()
      this.setData({ tab: id, profile: value || 'orders' })
      wx.pageScrollTo({ scrollTop: 0, duration: 0 })
      return id === 'tools' || d.tab === 'tools'
    }
    if (act === 'opsSection') {
      this.setData({ opsSection: id })
      return false
    }
    if (act === 'profile') {
      this.setData({ profile: id })
      return false
    }
    if (act === 'sheet') {
      this.setData({ sheet: id, form: {}, pin: '', staffLogin: false })
      return false
    }
    if (act === 'filter') {
      this.setData({ filter: Number(id) })
      this.render()
      return false
    }
    if (act === 'cell') {
      const cell = d.cells.find((x) => x.id === id)
      if (!cell) throw Error('找不到此格口')
      const orderForDoor = d.orders.find((x) => x.cell === id && ['paid', 'renting'].includes(x.state))
      if (orderForDoor) {
        this.setData({ sheet: 'doorOrder', form: { order: orderForDoor.id } })
        return false
      }
      if (!cell.available) {
        notice(id + ' · ' + cell.label)
        return false
      }
      id = cell.item.id
      act = 'detail'
    }
    if (act === 'detail') {
      this.setData({ selectedId: id, sheet: 'detail', quote: null, hours: 1 })
      this.render()
      return false
    }
    if (act === 'demoScan') {
      close()
      this.setData({ tab: 'grid' })
      if (d.me.limited || d.me.staff || !d.v.online || d.queue) return false
      act = 'join'
    }
    if (act === 'box' || act === 'scan' || act === 'manual') {
      const scan = act === 'scan' ? await call('scanCode', { onlyFromCamera: true }) : null
      const code = parseCode(
        scan
          ? parseCode(scan.path) || scan.result
          : act === 'manual'
            ? d.form.code
            : id
      )
      if (!code || !d.v.boxes.some((x) => x.id === code)) throw Error('柜号无效或不存在')
      if (code !== d.box && (d.move || d.queue)) throw Error('请先完成操作或退出排队')
      close()
      this.setData({ box: code, tab: act === 'box' && d.tab === 'tools' ? 'tools' : 'grid' })
      if (act === 'box' || d.me.limited || d.me.staff) return
      act = 'join'
    }
    if (act === 'join') {
      await post('join')
      notice('已加入购买队列')
      return
    }
    if (act === 'leave') {
      await post('leave')
      close()
      return
    }
    if (act === 'hours') {
      this.setData({
        hours: Math.max(1, Math.min(d.v.rules.maxHours, (Number(d.hours) || 0) + Number(value))),
        quote: null,
      })
      return false
    }
    if (act === 'quote') {
      const q = await post('quote', { item: item.id, hours: Number(d.hours) })
      this.setData({ quote: { ...q, amount: money(q.total), date: date(q.due) } })
      return
    }
    if (act === 'order') {
      const q = d.quote
      if (!q || !item) throw Error('请重新获取报价')
      const result = await post('order', {
        item: item.id,
        hours: Number(d.hours),
        total: q.total,
        quote: q.id,
        confirm: true,
      })
      profile()
      await this.pay(result.order, q.total)
      return
    }
    if (act === 'pay') {
      await this.pay(id, order.total)
      return
    }
    if (act === 'checkout') {
      await call('requestPayment', order.payArgs)
      return
    }
    if (act === 'cancel' || act === 'pick' || act === 'return') {
      if (d.physical && act !== 'cancel') {
        if (!(await confirm('确认开锁', '确认后 3 秒打开对应柜门。请确认现场柜门已准备好。')))
          return false
      }
      await post(act, { order: id })
      if (d.sheet === 'doorOrder') close()
      return
    }
    if (act === 'confirm' || act === 'demoClose' || act === 'demoFail') {
      await post(act, { move: id })
      if (act === 'confirm') {
        notice(d.move.purpose === 'return' ? '已提交归还，等待验收' : '操作已确认')
        if (['pick', 'return'].includes(d.move.purpose)) profile()
      }
      return
    }
    if (act === 'help' || act === 'report') {
      const note = await reason('提交情况说明')
      const entry = kind === 'appeal' ? d.scores.find((x) => x.order === id) : null
      if (note) {
        await post(act, { order: id, item: id, box: entry ? entry.box : d.box, kind, reason: note })
        close()
        notice('已提交，请在我的反馈中查看')
      }
      return
    }
    if (act === 'form') {
      const x = id ? [...d.owned, ...(d.ops ? d.ops.items : [])].find((t) => t.id === id) : null
      const free = d.available.filter((c) => c.zone !== 'T')
      const form = {
        item: id || '',
        mode: kind,
        cell: free.length ? free[0].id : '',
        cabinet: '',
        depositCell: '',
        size: 'small',
        rent: false,
        title: '',
        description: '',
        condition: '',
        price: '',
        asset: '',
        category: '',
        photo: '',
      }
      if (x)
        Object.assign(form, {
          title: x.title,
          description: x.description,
          category: x.category,
          condition: x.condition,
          rent: x.rent,
          cell: x.cell,
          size: x.size,
          price: money(x.price),
          revision: x.revision,
        })
      this.setData({ sheet: 'form', form })
      return false
    }
    if (act === 'set') {
      const form = { ...d.form, [kind]: kind === 'rent' ? value === 'yes' : value }
      if (kind === 'cabinet' && value !== d.form.cabinet) form.depositCell = ''
      if (kind === 'size' && value !== d.form.size) {
        form.cabinet = ''
        form.depositCell = ''
      }
      this.setData({ form })
      return false
    }
    if (act === 'photo') {
      const media = await call('chooseMedia', {
        count: 1,
        mediaType: ['image'],
        sizeType: ['compressed'],
      })
      const f = media.tempFiles[0]
      if (f.size > 550000) throw Error('图片须小于 550 KB')
      const photo = wx.getFileSystemManager().readFileSync(f.tempFilePath, 'base64')
      this.setData({ form: { ...d.form, photo } })
      return false
    }
    if (act === 'save') {
      const f = d.form
      if (d.physical && f.mode === 'stock') {
        if (!(await confirm('确认开锁补货', '确认后 3 秒打开 ' + f.cell + '。请确认现场柜门已准备好。')))
          return false
      }
      await post(f.mode, { ...f, price: priceInCents(f.price) })
      close()
      notice(f.mode === 'stock' ? (d.physical ? '已确认，3 秒后开锁' : '请放入并核对实物') : '已保存')
      return
    }
    if (act === 'choose') {
      const x = d.owned.find((t) => t.id === id)
      if (!x || x.state !== 'draft') throw Error('只有草稿可以选择存入格口')
      this.setData({ sheet: 'choose', form: { item: id, size: x.size } })
      return
    }
    if (act === 'deposit' || act === 'registerDeposit') {
      const registering = act === 'registerDeposit'
      const cellId = registering ? d.form.depositCell : id
      const cabinetId = registering ? d.form.cabinet : value
      const cabinet = d.v.depositBoxes[d.form.size].find((choice) => choice.id === cabinetId)
      if (!cabinet || !cabinet.cells.some((cell) => cell.id === cellId))
        throw Error('格口已不可用，请重新选择')
      const params = registering ? { ...d.form, price: priceInCents(d.form.price) } : {}
      if (cabinet.id !== d.box) {
        if (d.queue?.order || d.move) throw Error('请先处理本柜的取货订单或柜门操作')
        if (!(await confirm('确认当前所在柜体', cabinet.name + ' · ' + cabinet.id + ' · ' + cellId))) {
          return false
        }
      }
      await post(registering ? 'draftAndDeposit' : 'deposit', {
        ...params,
        box: cabinet.id,
        item: d.form.item,
        cell: cellId,
      })
      close()
      this.setData({ box: cabinet.id })
      return
    }
    if (['resume', 'withdraw', 'remove', 'approve', 'reject'].includes(act)) {
      if (act !== 'resume' && !(await confirm('确认操作', '请核对商品及格口。操作提交后立即生效。')))
        return false
      if (d.physical && ['resume', 'withdraw'].includes(act)) {
        if (!(await confirm('确认开锁', '确认后 3 秒打开对应柜门。请确认现场柜门已准备好。')))
          return false
      }
      await post(act, { item: id, revision: Number(value) })
      return
    }
    if (act === 'unlock') {
      await this.unlockChannel(Number(id))
      return
    }
    if (act === 'inspectLock') {
      const latest = d.bench?.history?.[0]
      if (!latest) throw Error('没有需要核对的开锁记录')
      await api('bench/inspect', { id: latest.id }, key())
      notice('已记录现场核对')
      return
    }
    if (
      ['inspect', 'resolve', 'settle', 'maintenance', 'pause', 'reconcile', 'staffConfirm'].includes(
        act
      )
    ) {
      const note = await reason(
        kind === 'refund'
          ? '已核实未交付，确认退款？'
          : act === 'reconcile'
            ? '已现场核对门已关及实物？'
            : act === 'inspect'
              ? '核对资产、配件与干燥情况'
              : '填写处理依据或凭据'
      )
      if (note)
        await post(act, {
          caseId: id,
          move: id,
          order: id,
          cell: id,
          block: kind === 'block',
          pause: kind === 'pause',
          result: kind,
          reason: note,
        })
    }
  },
  async pay(id, total) {
    if (
      !(await confirm(
        this.data.demo && !this.data.physical ? '模拟付款' : '确认付款',
        '¥' + money(total) + (this.data.demo && !this.data.physical ? ' · 不会真实扣款' : '')
      ))
    )
      return
    await this.send('pay', { order: id, total })
    notice(this.data.demo && !this.data.physical ? '模拟付款成功，请开门取物' : '正在核实，请在订单中继续支付')
  },
  async unlockChannel(channel) {
    const bench = this.data.bench || (await api('bench/state'))
    if (!bench.online) throw Error('设备离线。')
    const cell = this.data.cells.find((item) => item.channel === channel)
    if (
      !(await confirm(
        '确认开锁',
        '将操作通道 ' + channel + (cell ? ' · ' + cell.id : '') + '。确认后等待 3 秒再开锁。请确认现场柜门已准备好。'
      ))
    )
      return
    if (bench.inspectionRequired) {
      const latest = bench.history[0]
      if (!(await confirm('请先核对柜门', '上次开锁结果未知。确认现场柜门状态后继续。'))) return
      await api('bench/inspect', { id: latest.id }, key())
    }
    for (let left = 3; left > 0; left--) {
      this.setData({ delayLeft: left })
      await new Promise((resolve) => setTimeout(resolve, 1000))
    }
    this.setData({ delayLeft: 0 })
    const latest = await api('bench/state')
    try {
      await api(
        'unlock',
        {
          id: key(),
          instanceId: latest.instanceId,
          channel,
          confirmed: true,
          checkedId: latest.inspectionRequired ? latest.history[0]?.id : undefined,
        },
        key()
      )
      notice('已发送开锁')
    } catch (e) {
      const labels = {
        offline: '设备离线。',
        busy: '上一条指令尚未结束。',
        inspection_required: '请先在现场核对上次操作后的柜门状态。',
        service_restarted: '服务已重启，请核对设备后再次确认。',
        operator_login_required: '请先登录管理员。',
        maintenance: '该柜门或整柜已停用。',
      }
      throw Error(labels[e.message] || e.message || '开锁未被接受')
    }
  },
})
