;(() => {
const $ = (id) => document.getElementById(id)
const statusLabels = {
  queued: '等待设备领取',
  dispatched: '已派发，等待回执',
  controller_ack: '控制板已应答',
  door_open_confirmed: '检测到柜门已开',
  rejected: '设备拒绝',
  expired: '指令已过期',
  io_error: '设备通信失败',
  unknown: '结果未知',
}
const errorLabels = {
  offline: '设备离线。',
  busy: '上一条指令尚未结束。',
  inspection_required: '请先在现场核对上次操作后的柜门状态。',
  service_restarted: '服务已重启，请核对设备后再次确认。',
  session_full: '本次记录已满，请核对柜门后重启服务。',
  operator_login_required: '请先在本页登录管理员。',
  maintenance: '该柜门或整柜已由管理员停用。',
}
const reasons = { timeout: '超时', offline: '设备离线', device_restarted: '设备重启', maintenance: '管理员已停用' }
const time = new Intl.DateTimeFormat('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
const UNLOCK_DELAY_MS = 3000
let state
let sending = false
let error = ''
let historyKey
let confirmation
let cardsKey
let buttons = []
let delayLeft = 0
const needsInspection = (operation) => ['unknown', 'io_error'].includes(operation?.status)
const loggedIn = () => Boolean(sessionStorage.getItem('sb-token'))
const authHeaders = () => {
  const value = 'Bearer ' + (sessionStorage.getItem('sb-token') ?? '')
  return { Authorization: value, 'X-ShareBox-Session': value }
}

function renderLogin() {
  const ready = loggedIn()
  $('lock-login').hidden = ready
  $('lock-login-state').textContent = ready ? '已登录管理员。' : '开锁前先登录管理员。'
}

function renderCards(channels, enabled, disabled) {
  const key = channels.join(',')
  if (cardsKey !== key) {
    cardsKey = key
    $('lock-goods').replaceChildren(
      ...channels.map((channel) => {
        const card = document.createElement('article')
        card.className = 'lock-card'
        const number = document.createElement('strong')
        number.textContent = '通道 ' + channel
        const button = document.createElement('button')
        button.type = 'button'
        button.className = 'lock-action'
        button.addEventListener('click', () => choose(channel))
        card.append(number, button)
        return card
      })
    )
    buttons = [...$('lock-goods').querySelectorAll('button')]
  }
  buttons.forEach((button, index) => {
    const available = enabled.includes(channels[index])
    button.disabled = disabled || !available
    button.textContent = available ? '开锁 · 通道 ' + channels[index] : '已停用'
  })
}

function render() {
  const latest = state?.history[0]
  const physical = state?.mode === 'physical'
  const pending = ['queued', 'dispatched'].includes(latest?.status)
  $('lock-connection').textContent = state ? (state.online ? '设备在线' : '设备离线') : '服务离线'
  $('lock-connection').className = state?.online ? 'online' : ''
  renderLogin()
  renderCards(state?.channels ?? [], state?.enabledChannels ?? [], !state?.online || pending || sending)
  $('lock-notice').textContent =
    delayLeft > 0
      ? delayLeft + ' 秒后开锁。'
      : error ||
        (!state
          ? '等待网站服务。'
          : !state.online
            ? '设备上线后可操作。'
            : pending
              ? statusLabels[latest.status]
              : physical && (state.inspectionRequired || needsInspection(latest))
                ? '请在现场核对柜门状态。'
                : '')
  if (!state) return
  const nextKey = JSON.stringify([state.instanceId, state.history])
  if (nextKey === historyKey) return
  historyKey = nextKey
  $('lock-empty').hidden = state.history.length !== 0
  $('lock-history').replaceChildren(
    ...state.history.map((operation) => {
      const item = document.createElement('li')
      const top = document.createElement('div')
      top.className = 'log-top'
      const label = document.createElement('strong')
      label.textContent =
        !physical && operation.status === 'door_open_confirmed'
          ? '模拟开门已确认'
          : statusLabels[operation.status]
      const timestamp = document.createElement('time')
      timestamp.dateTime = operation.updatedAt
      timestamp.textContent = time.format(new Date(operation.updatedAt))
      top.append(label, timestamp)
      const meta = document.createElement('span')
      meta.className = 'log-meta'
      const reason = reasons[operation.reason]
      meta.textContent = '通道 ' + operation.channel + ' · ' + operation.id + (reason ? ' · ' + reason : '')
      item.append(top, meta)
      return item
    })
  )
}

async function refresh() {
  try {
    const response = await fetch('/api/bench/state', { signal: AbortSignal.timeout(8000) })
    if (!response.ok) throw new Error()
    const next = await response.json()
    if (state && next.instanceId !== state.instanceId) error = errorLabels.service_restarted
    state = next
  } catch {
    state = null
    error = '网站连接中断，请稍候。'
  }
  if (state && error === '网站连接中断，请稍候。') error = ''
  render()
}

async function send(snapshot, channel, confirmed = false) {
  if (sending || !snapshot?.online) return
  sending = true
  error = ''
  delayLeft = 0
  render()
  try {
    const response = await fetch('/api/unlock', {
      method: 'POST',
      signal: AbortSignal.timeout(8000),
      headers: {
        'Content-Type': 'application/json',
        ...authHeaders(),
      },
      body: JSON.stringify({
        id: crypto.randomUUID(),
        instanceId: snapshot.instanceId,
        channel,
        confirmed,
        checkedId: confirmed && $('lock-inspected').checked ? snapshot.history[0]?.id : undefined,
      }),
    })
    if (!response.ok) {
      const result = await response.json()
      if (result.error === 'operator_login_required') sessionStorage.removeItem('sb-token')
      error = errorLabels[result.error] ?? '指令未被接受。'
    }
  } catch {
    error = '未收到网页请求回执，请先查看操作记录。'
  }
  await refresh()
  sending = false
  render()
}

function choose(channel) {
  if (!loggedIn()) {
    error = '请先在本页登录管理员。'
    render()
    $('lock-pin').focus()
    return
  }
  if (!state?.online) return
  if (state.mode === 'simulation') {
    void send(state, channel)
    return
  }
  confirmation = { snapshot: state, channel }
  $('lock-confirm-text').textContent =
    '将操作通道 ' + channel + '。确认后等待 3 秒再开锁。请确认现场柜门已准备好。'
  const inspect = state.inspectionRequired || needsInspection(state.history[0])
  $('lock-inspect-label').hidden = !inspect
  $('lock-inspected').checked = false
  $('lock-confirm-unlock').disabled = inspect
  $('lock-confirm').returnValue = ''
  $('lock-confirm').showModal()
}

$('lock-inspected').addEventListener('change', () => {
  $('lock-confirm-unlock').disabled = !$('lock-inspected').checked
})

async function unlockAfterDelay(channel) {
  if (sending || !state?.online) return
  sending = true
  error = ''
  for (let left = UNLOCK_DELAY_MS / 1000; left > 0; left--) {
    delayLeft = left
    render()
    await new Promise((resolve) => setTimeout(resolve, 1000))
    if (!state?.online) {
      delayLeft = 0
      sending = false
      error = '设备离线。'
      render()
      return
    }
  }
  delayLeft = 0
  sending = false
  if (state.inspectionRequired && confirmation?.snapshot.history[0]?.id) {
    await fetch('/api/bench/inspect', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...authHeaders(),
      },
      body: JSON.stringify({ id: confirmation.snapshot.history[0].id }),
    })
  }
  await send(state, channel, true)
}

$('lock-confirm').addEventListener('close', () => {
  if ($('lock-confirm').returnValue === 'unlock') void unlockAfterDelay(confirmation.channel)
})

$('lock-login').addEventListener('submit', async (event) => {
  event.preventDefault()
  $('lock-login-state').textContent = '正在登录。'
  try {
    const response = await fetch('/api/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ account: 'staff', pin: $('lock-pin').value }),
    })
    const result = await response.json()
    if (!response.ok || !result.token) {
      $('lock-login-state').textContent = '值班码不正确。'
      return
    }
    sessionStorage.setItem('sb-token', result.token)
    $('lock-pin').value = ''
    error = ''
    render()
  } catch {
    $('lock-login-state').textContent = '登录失败，请稍候再试。'
  }
})

async function pollState() {
  await refresh()
  setTimeout(pollState, 700)
}

void pollState()
})()
