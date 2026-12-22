const $ = (id) => document.getElementById(id)
const node = (tag, str = '', cls = '') => {
  const el = document.createElement(tag)
  el.className = cls
  el.textContent = str
  return el
}
let data = [],
  filter = 'all',
  selected,
  last = ''
function render() {
  const box = data.find((b) => b.id === $('boxes').value)
  if (!box) return
  const search = $('search').value.toLowerCase().trim()
  const items = box.items.filter(
    (x) =>
      (filter === 'all' || x.peer === (filter === 'peer')) &&
      (x.title + x.cell + x.category).toLowerCase().includes(search)
  )
  $('location').textContent = box.name + '　·　' + box.id
  $('count').textContent = items.length
  $('empty').textContent = !box.online
    ? '当前柜体离线或检修中'
    : items.length
      ? ''
      : '暂无匹配的在售商品'
  $('goods').replaceChildren(
    ...items.map((x) => {
      const card = node('button', '', 'product')
      const title = node('h3', x.title)
      const art = node('div', '', 'art ' + x.cell[0])
      const img = node('img')
      img.src = x.photo ? '/media/' + x.photo : '/assets/' + x.icon + '.svg'
      img.alt = ''
      art.append(img, node('label', x.cell))
      const attr = node('div', '', 'attr')
      attr.append(
        node('strong', '¥' + (x.price / 100).toFixed(2)),
        node('span', x.peer ? '同学交易' : '校园自营')
      )
      card.append(art, title, attr)
      card.onclick = () => {
        selected = x.id
        showDetail(x, card)
        $('detail').showModal()
      }
      if (selected === x.id) showDetail(x, card)
      return card
    })
  )
  if (selected && !items.some((x) => x.id === selected))
    $('inside').replaceChildren(node('h3', '商品状态已变更，请重新选择'))
}
function showDetail(x, card) {
  $('inside').replaceChildren(
    ...[...card.children].map((e) => e.cloneNode(true)),
    node('p', [x.category, x.condition, x.description].filter(Boolean).join(' · ')),
    node('p', '请到 ' + x.cell + ' 所在柜体，用微信小程序扫码购买。取走后不支持退货。', 'hint')
  )
}
$('detail').onclose = () => {
  selected = null
}
$('filters').onclick = (e) => {
  if (!e.target.dataset.k) return
  filter = e.target.dataset.k
  for (const b of $('filters').children) b.classList.toggle('active', b.dataset.k === filter)
  render()
}
$('search').oninput = render
$('boxes').onchange = render
async function sync() {
  try {
    const res = await fetch('/api/catalog', { signal: AbortSignal.timeout(4500) })
    if (!res.ok) throw Error()
    const result = await res.json()
    $('status').textContent =
      (result.demo ? '演示库存　' : '') + '已同步 ' + new Date().toLocaleTimeString('zh-CN')
    $('status').className = ''
    if (JSON.stringify(result.boxes) !== last) {
      data = result.boxes
      last = JSON.stringify(data)
      const value = $('boxes').value
      $('boxes').replaceChildren(...data.map((b) => new Option(b.name, b.id)))
      if (data.some((b) => b.id === value)) $('boxes').value = value
      render()
    }
  } catch {
    $('status').className = 'offline'
    $('status').textContent = '连接中断 · 库存可能已过期'
  } finally {
    setTimeout(sync, 3000)
  }
}
sync()
