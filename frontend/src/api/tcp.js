import axios from 'axios'

const api = axios.create({
  baseURL: '/api/tcp',
  timeout: 10000,
})

/** 获取当前 TCP 连接状态 */
export function getTcpState() {
  return api.get('/state')
}

/** 三次握手建立连接 */
export function startHandshake() {
  return api.post('/handshake')
}

/** 四次挥手释放连接 */
export function startTeardown() {
  return api.post('/teardown')
}

/** 重置连接状态 */
export function resetTcp() {
  return api.post('/reset')
}
