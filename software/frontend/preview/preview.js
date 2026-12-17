// Development-only browser harness. Run the actual Page, WXML and WXSS from
// miniprogram/. All expressions come from local templates, never user input.
const root = document.querySelector('main')
const toast = document.querySelector('aside')
const modules = {}
let page, timer, dataFile
const fail = (e) => wx.showToast({ title: e.message || String(e) })
const wx = {
  getStorageSync: (k) => sessionStorage.getItem(k),
  setStorageSync: (k, v) => sessionStorage.setItem(k, v),
  removeStorageSync: (k) => sessionStorage.removeItem(k),
  stopPullDownRefresh() {},
  pageScrollTo({ scrollTop }) {
    scrollTo(0, scrollTop)
  },
  request({ url, data, method, header, success, fail }) {
    fetch(url, {
      method,
      body: data ? JSON.stringify(data) : undefined,
      headers: header,
      signal: AbortSignal.timeout(10000),
    })
      .then(async (r) => success({ statusCode: r.status, data: await r.json() }))
      .catch(fail)
  },
  showToast({ title }) {
    clearTimeout(timer)
    toast.hidden = false
    toast.textContent = title
    timer = setTimeout(() => (toast.hidden = true), 2400)
  },
  showModal({ title, content, editable, success }) {
    if (editable) {
      const value = prompt(title)
      success({ confirm: value !== null, content: value })
    } else success({ confirm: confirm(title + '\n' + content) })
  },
  scanCode({ success, fail }) {
    const result = prompt('模拟扫码，输入柜号', 'SB26-001')
    result ? success({ result }) : fail({ errMsg: 'cancel' })
  },
  chooseMedia({ success, fail }) {
    const input = document.createElement('input')
    input.type = 'file'
    input.accept = 'image/png,image/jpeg'
    input.oncancel = () => fail({ errMsg: 'cancel' })
    input.onchange = () => {
      const file = input.files[0],
        reader = new FileReader()
      reader.onload = () => {
        dataFile = reader.result.split(',')[1]
        success({ tempFiles: [{ size: file.size }] })
      }
      reader.onerror = () => fail({ errMsg: '读取失败' })
      reader.readAsDataURL(file)
    }
    input.click()
  },
  getFileSystemManager() {
    return { readFileSync: () => dataFile }
  },
}
const expressions = new Map()
function value(expr, scope) {
  if (!expressions.has(expr)) expressions.set(expr, new Function('d', 'with(d){return (' + expr + ')}'))
  try {
    return expressions.get(expr)(scope)
  } catch {
    return undefined
  }
}
function tree(parent, scope) {
  let matched = false
  for (const node of [...parent.childNodes]) {
    const fill = (str) => str.replace(/{{(.*?)}}/g, (_, expr) => value(expr, scope) ?? '')
    if (node.nodeType === 3) {
      node.textContent = fill(node.textContent)
      continue
    }
    if (node.nodeType !== 1) continue
    const get = (k) => node.getAttribute(k),
      has = (k) => node.hasAttribute(k)
    const val = (k) => value(get(k).slice(2, -2), scope)
    if (has('wx:for')) {
      const group = document.createDocumentFragment()
      ;(val('wx:for') || []).forEach((item, index) => {
        const sub = document.createDocumentFragment(),
          copy = node.cloneNode(true)
        copy.removeAttribute('wx:for')
        sub.append(copy)
        tree(sub, { ...scope, [get('wx:for-item') || 'item']: item, index })
        group.append(sub)
      })
      node.replaceWith(group)
      continue
    }
    if (has('wx:if')) matched = false
    if (has('wx:if') || has('wx:elif') || has('wx:else')) {
      if (matched || (!has('wx:else') && !val(has('wx:if') ? 'wx:if' : 'wx:elif'))) {
        node.remove()
        continue
      }
      matched = true
    }
    for (const attr of [...node.attributes])
      if (!attr.name.startsWith('wx:')) attr.value = fill(attr.value)
    if (node.tagName === 'IMG') node.src = get('data-src')
    if (node.tagName === 'INPUT') {
      if (has('password')) node.type = 'password'
      if (get('type') === 'digit' || get('type') === 'number') {
        node.type = 'text'
        node.inputMode = 'decimal'
      }
    }
    tree(node, scope)
  }
}
async function source(file) {
  return (await fetch('/miniprogram/' + file)).text()
}
async function boot() {
  const style = document.createElement('style')
  style.textContent = (await source('app.wxss'))
    .replace(/\bpage\s*\{/g, 'body{')
    .replace(/view,\s*input/g, 'div,input')
    .replace(/([0-9.]+)rpx/g, (_, n) => n / 7.5 + 'vw')
    .replace('.picture image', '.picture img')
  document.head.append(style)
  let xml = await source('pages/main/main.wxml')
  for (const match of [...xml.matchAll(/<include src="(.*?)"\s*\/>/g)]) {
    xml = xml.replace(match[0], await source('pages/main/' + match[1]))
  }
  const tpl = document.createElement('template')
  tpl.innerHTML = xml
    .replace(/<\/?view\b/g, (x) => x.replace('view', 'div'))
    .replace(/<\/?text\b/g, (x) => x.replace('text', 'span'))
    .replace(/<image\b/g, '<img')
    .replace(/ src=/g, ' data-src=')
  let queued = false,
    lastTab
  function paint() {
    queued = false
    const field = document.activeElement.dataset.field
    const at = field ? document.activeElement.selectionStart : 0
    const sheet = root.querySelector('.sheet')?.scrollTop || 0
    const next = tpl.content.cloneNode(true)
    tree(next, page.data)
    root.replaceChildren(next)
    if (root.querySelector('.sheet')) root.querySelector('.sheet').scrollTop = sheet
    if (field) {
      const f = root.querySelector('[data-field="' + field + '"]')
      if (f) {
        f.focus({ preventScroll: true })
        f.setSelectionRange(at, at)
      }
    }
    if (lastTab !== page.data.tab) scrollTo(0, 0)
    lastTab = page.data.tab
  }
  function Page(p) {
    page = p
    p.setData = (patch) => {
      Object.assign(p.data, patch)
      if (!queued) {
        queued = true
        queueMicrotask(paint)
      }
    }
  }
  for (const file of ['config', 'client', 'pages/main/model', 'pages/main/main']) {
    const mod = { exports: {} }
    new Function('wx', 'Page', 'module', 'require', await source(file + '.js'))(
      wx,
      Page,
      mod,
      (k) => modules[k.split('/').pop()]
    )
    if (file === 'config') mod.exports.origin = location.origin
    modules[file.split('/').pop()] = mod.exports
  }
  root.onclick = (e) => {
    const target = e.target.closest('[bindtap]')
    if (target) page.tap({ currentTarget: target })
  }
  root.oninput = (e) => page.input({ currentTarget: e.target, detail: { value: e.target.value } })
  document.onvisibilitychange = () => (document.hidden ? page.onHide() : page.onShow())
  const query = new URLSearchParams(location.search)
  page.onLoad({ scene: query.get('scene'), operatorPreview: query.get('role') === 'operator' })
  page.onShow()
}
boot().catch(fail)
