const { origin } = require('./config')
function api(path, data, key) {
  return new Promise((resolve, reject) => {
    wx.request({
      url: origin + '/api/' + path,
      method: data ? 'POST' : 'GET',
      data,
      timeout: 10000,
      header: {
        'content-type': 'application/json',
        Authorization: 'Bearer ' + (wx.getStorageSync('sb-token') || ''),
        'Idempotency-Key': key || 'read-only',
      },
      success(res) {
        if (res.statusCode === 200) return resolve(res.data)
        const err = new Error(res.data.error || '请求失败')
        err.code = res.statusCode
        reject(err)
      },
      fail() {
        reject(new Error('无法连接服务，请检查网络后重试'))
      },
    })
  })
}
function parseCode(raw) {
  let value = String(raw || '').trim()
  try {
    value = decodeURIComponent(value)
  } catch {
    return ''
  }
  const match =
    value.match(/(?:^|[?&])(?:scene=)?(?:bc|boxCode|scene)=([a-z0-9_-]+)(?:&|$)/i) ||
    value.match(/\/b\/([a-z0-9_-]+)(?:[/?#]|$)/i)
  value = match ? match[1] : value
  return /^[a-z0-9_-]{4,32}$/i.test(value) ? value.toUpperCase() : ''
}
const call = (name, opts = {}) =>
  new Promise((resolve, reject) =>
    wx[name]({ ...opts, success: resolve, fail: (e) => reject(new Error(e.errMsg || '操作取消')) })
  )
function key() {
  return Date.now() + '-' + Math.random().toString(36).slice(2)
}
module.exports = { api, origin, parseCode, call, key }
