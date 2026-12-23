const elements = Object.fromEntries([
  'mode', 'connection', 'device', 'count', 'goods', 'notice', 'empty', 'history',
  'confirm', 'confirm-text', 'inspect-label', 'inspected', 'confirm-unlock',
  'login', 'pin', 'login-state',
].map(id => [id, document.getElementById(id)]));

const statusLabels = {
  queued: '等待设备领取',
  dispatched: '已派发，等待回执',
  controller_ack: '控制板已应答',
  door_open_confirmed: '检测到柜门已开',
  rejected: '设备拒绝',
  expired: '指令已过期',
  io_error: '设备通信失败',
  unknown: '结果未知',
};

const errorLabels = {
  offline: '设备离线。',
  busy: '上一条指令尚未结束。',
  inspection_required: '请先在现场核对上次操作后的柜门状态。',
  service_restarted: '服务已重启，请核对设备后再次确认。',
  session_full: '本次记录已满，请核对柜门后重启本地服务。',
  operator_login_required: '请先在本页登录值班员。',
  maintenance: '该柜门或整柜已由管理员停用。',
};

const reasons = { timeout: '超时', offline: '设备离线', device_restarted: '设备重启', maintenance: '管理员已停用' };
const time = new Intl.DateTimeFormat('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
let state;
let sending = false;
let error = '';
let historyKey;
let confirmation;
let cardsKey;
let buttons = [];
let refreshRequest = 0;
let delayLeft = 0;
const UNLOCK_DELAY_MS = 3000;

const needsInspection = operation => ['unknown', 'io_error'].includes(operation?.status);
const loggedIn = () => Boolean(sessionStorage.getItem('sb-token'));

function renderLogin() {
  const ready = loggedIn();
  elements.login.hidden = ready;
  elements['login-state'].textContent = ready ? '已登录值班员。' : '开锁前先在本页登录。';
}

function renderCards(channels, enabled, disabled) {
  const key = channels.join(',');
  if (cardsKey !== key) {
    cardsKey = key;
    const colors = ['', 'T', 'C'];
    const cards = channels.map((channel, index) => {
      const card = document.createElement('article');
      card.className = 'product';
      const art = document.createElement('div');
      art.className = 'art ' + colors[index];
      const number = document.createElement('span');
      number.className = 'lock-number';
      number.textContent = String(channel).padStart(2, '0');
      art.append(number);
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'lock-action';
      button.textContent = `测试开锁 · ${channel}`;
      button.setAttribute('aria-label', `测试开锁 · 通道 ${channel}`);
      button.addEventListener('click', () => choose(channel));
      card.append(art, button);
      return card;
    });
    elements.goods.replaceChildren(...cards);
    buttons = cards.map(card => card.querySelector('button'));
  }
  buttons.forEach((button, index) => {
    const available = enabled.includes(channels[index]);
    button.disabled = disabled || !available;
    button.textContent = available ? `测试开锁 · ${channels[index]}` : '已停用';
  });
}

function render() {
  const latest = state?.history[0];
  const physical = state?.mode === 'physical';
  const pending = ['queued', 'dispatched'].includes(latest?.status);
  elements.mode.textContent = state ? (physical ? '实体模式' : '模拟模式') : '正在连接';
  elements.mode.classList.toggle('physical', physical);
  elements.connection.textContent = state ? (state.online ? '设备在线' : '设备离线') : '服务离线';
  elements.connection.classList.toggle('online', Boolean(state?.online));
  elements.device.textContent = state?.deviceId ?? '';
  elements.count.textContent = state ? state.channels.length : '';
  renderLogin();
  renderCards(state?.channels ?? [], state?.enabledChannels ?? [], !state?.online || pending || sending);
  elements.notice.textContent = delayLeft > 0 ? `${delayLeft} 秒后开锁。` : error || (!state ? '等待本地服务。'
    : !state.online ? '设备上线后可操作。'
    : pending ? statusLabels[latest.status]
    : physical && needsInspection(latest) ? '请在现场核对柜门状态。' : '');

  if (!state) return;
  const nextKey = JSON.stringify([state.instanceId, state.history]);
  if (nextKey === historyKey) return;
  historyKey = nextKey;
  elements.empty.hidden = state.history.length !== 0;
  elements.history.replaceChildren(...state.history.map(operation => {
    const item = document.createElement('li');
    const top = document.createElement('div');
    top.className = 'log-top';
    const label = document.createElement('strong');
    label.textContent = !physical && operation.status === 'door_open_confirmed'
      ? '模拟开门已确认' : statusLabels[operation.status];
    label.classList.toggle('log-warning', needsInspection(operation));
    const timestamp = document.createElement('time');
    timestamp.dateTime = operation.updatedAt;
    timestamp.textContent = time.format(new Date(operation.updatedAt));
    top.append(label, timestamp);
    const meta = document.createElement('span');
    meta.className = 'log-meta';
    const reason = reasons[operation.reason];
    meta.textContent = `通道 ${operation.channel} · ${operation.id}${reason ? ` · ${reason}` : ''}`;
    item.append(top, meta);
    return item;
  }));
}

async function refresh() {
  const request = ++refreshRequest;
  try {
    const response = await fetch('/api/bench/state', { signal: AbortSignal.timeout(2500) });
    if (!response.ok) throw new Error();
    const next = await response.json();
    if (request !== refreshRequest) return;
    if (state && next.instanceId !== state.instanceId) error = errorLabels.service_restarted;
    state = next;
  } catch {
    if (request !== refreshRequest) return;
    state = null;
    error = '本地服务连接中断，请稍候。';
  }
  if (state && error === '本地服务连接中断，请稍候。') error = '';
  render();
}

async function send(snapshot, channel, confirmed = false) {
  if (sending || !snapshot?.online) return;
  sending = true;
  error = '';
  delayLeft = 0;
  render();
  try {
    const response = await fetch('/api/unlock', {
      method: 'POST',
      signal: AbortSignal.timeout(3000),
      headers: {
        'Content-Type': 'application/json',
        Authorization: 'Bearer ' + (sessionStorage.getItem('sb-token') ?? ''),
      },
      body: JSON.stringify({
        id: crypto.randomUUID(), instanceId: snapshot.instanceId, channel,
        confirmed, checkedId: confirmed && elements.inspected.checked ? snapshot.history[0]?.id : undefined,
      }),
    });
    if (!response.ok) {
      const result = await response.json();
      if (result.error === 'operator_login_required') sessionStorage.removeItem('sb-token');
      error = errorLabels[result.error] ?? '指令未被接受。';
    }
  } catch {
    error = '未收到网页请求回执，请先查看操作记录。';
  }
  await refresh();
  sending = false;
  render();
}

function choose(channel) {
  if (!loggedIn()) {
    error = '请先在本页登录值班员。';
    render();
    elements.pin.focus();
    return;
  }
  if (!state?.online) return;
  if (state.mode === 'simulation') {
    void send(state, channel);
    return;
  }
  confirmation = { snapshot: state, channel };
  elements['confirm-text'].textContent = `将操作 ${state.deviceId} 的通道 ${channel}。确认后等待 3 秒再开锁。请确认现场柜门已准备好。`;
  const inspect = needsInspection(state.history[0]);
  elements['inspect-label'].hidden = !inspect;
  elements.inspected.checked = false;
  elements['confirm-unlock'].disabled = inspect;
  elements.confirm.returnValue = '';
  elements.confirm.showModal();
}

elements.inspected.addEventListener('change', () => {
  elements['confirm-unlock'].disabled = !elements.inspected.checked;
});

async function unlockAfterDelay(channel) {
  if (sending || !state?.online) return;
  sending = true;
  error = '';
  for (let left = UNLOCK_DELAY_MS / 1000; left > 0; left--) {
    delayLeft = left;
    render();
    await new Promise(resolve => setTimeout(resolve, 1000));
    if (!state?.online) {
      delayLeft = 0;
      sending = false;
      error = '设备离线。';
      render();
      return;
    }
  }
  delayLeft = 0;
  sending = false;
  await send(state, channel, true);
}

elements.confirm.addEventListener('close', () => {
  if (elements.confirm.returnValue === 'unlock') void unlockAfterDelay(confirmation.channel);
});

elements.login.addEventListener('submit', async event => {
  event.preventDefault();
  elements['login-state'].textContent = '正在登录。';
  try {
    const response = await fetch('/api/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ account: 'staff', pin: elements.pin.value }),
    });
    const result = await response.json();
    if (!response.ok || !result.token) {
      elements['login-state'].textContent = '值班码不正确。';
      return;
    }
    sessionStorage.setItem('sb-token', result.token);
    elements.pin.value = '';
    error = '';
    render();
  } catch {
    elements['login-state'].textContent = '登录失败，请稍候再试。';
  }
});

async function pollState() {
  await refresh();
  setTimeout(pollState, 700);
}

void pollState();
