import axios from 'axios'

const api = axios.create({
  baseURL: '/api/knowledge',
  timeout: 10000,
})

/** 获取知识图谱数据 */
export function getKnowledgeGraph() {
  return api.get('/graph')
}

/** 获取单个知识点详情 */
export function getKnowledgeItem(itemId) {
  return api.get(`/item/${itemId}`)
}

/** 创建知识点 */
export function createKnowledgeItem(data) {
  return api.post('/item', data, {
    params: data
  })
}

/** 更新知识点 */
export function updateKnowledgeItem(itemId, data) {
  return api.put(`/item/${itemId}`, data, {
    params: data
  })
}

/** 删除知识点 */
export function deleteKnowledgeItem(itemId) {
  return api.delete(`/item/${itemId}`)
}

/** 获取某层的知识点 */
export function getLayerItems(layerName) {
  return api.get(`/layer/${layerName}`)
}
