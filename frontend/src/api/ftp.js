import axios from 'axios'

const api = axios.create({
  baseURL: '/api/ftp',
  timeout: 10000,
})

/** 获取当前 FTP 会话状态 */
export function getFtpState() {
  return api.get('/state')
}

/** 建立控制连接 */
export function connectFtp() {
  return api.post('/connect')
}

/** 用户登录 */
export function loginFtp(username, password) {
  return api.post('/login', { username, password })
}

/** 用户注册 */
export function registerFtp(username, password, email) {
  return api.post('/register', { username, password, email })
}

/** 文件传输（上传/下载） */
export function transferFtp(filename, mode) {
  return api.post('/transfer', { filename, mode })
}

/** 上传文件 */
export function uploadFtpFile(file) {
  const formData = new FormData()
  formData.append('file', file)
  return api.post('/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  })
}

/** 下载文件 */
export function getDownloadUrl(filename) {
  return `/api/ftp/download/${filename}`
}

/** 获取文件列表 */
export function getFtpFiles() {
  return api.get('/files')
}

/** 重置 FTP 会话 */
export function resetFtp() {
  return api.post('/reset')
}
