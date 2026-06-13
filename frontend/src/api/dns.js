import axios from 'axios'

const api = axios.create({
  baseURL: '/api/dns',
  timeout: 10000,
})

/** 发起 DNS 解析 */
export function resolveDomain(domain) {
  return api.post('/resolve', { domain })
}

/** 获取当前缓存表 */
export function getCache() {
  return api.get('/cache')
}

/** 重置缓存到初始状态 */
export function resetCache() {
  return api.post('/reset')
}
